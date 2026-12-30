#!/usr/bin/env python3
"""Tools for writing lesson pages on the HL7 study site.

  section.py status                     progress of every chapter group
  section.py start   NUM WORKDIR        standard text + page list for NUM and its subsections
  section.py extract NUM WORKDIR        copy existing lesson bodies out of the site, for editing
  section.py fields  FILE [FILE...]     decode example messages into numbered fields
  section.py build   NUM WORKDIR [--dry] [--replace]
                                        validate the bodies, wrap them, write sections/*.html
  section.py sync                       refresh index.html, sections.json and catalog.js
  section.py live    NUM                wait until GitHub Pages serves the local pages

WORKDIR holds text/NUM.txt (read) and bodies/NUM.html (written by hand).
Add --repo PATH to work on another checkout.
"""
import argparse, html, json, os, re, subprocess, sys, time, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

PDF = "V28_CH02_Control.pdf"
LIVE = "https://blo75ck.github.io/hl7-exam-site/"
# Breadcrumb names that are shorter than the section title.
SHORT = {"2.10": "Special protocols"}
NAV_LIMIT = 30  # groups with more pages than this get a sidebar around the current page only

esc = lambda s: html.escape(s, quote=True).replace("&#x27;", "'")
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())


class Site:
    def __init__(self, repo):
        self.repo = Path(repo)
        self.sections = json.loads((self.repo / "sections.json").read_text(encoding="utf-8-sig"))
        self.by = {s["number"]: s for s in self.sections}

    def page(self, num):
        return self.repo / "sections" / f"{num}.html"

    def explained(self, num):
        return 'class="placeholder"' not in self.page(num).read_text(encoding="utf-8")

    def tree(self, num):
        """num and everything below it, in reading order."""
        if num not in self.by:
            sys.exit(f"Section {num} is not in sections.json")
        return [s for s in self.sections if s["number"] == num or s["number"].startswith(num + ".")]


def group_of(num):
    return ".".join(num.split(".")[:2])


def parent_of(num):
    return num.rpartition(".")[0]


# ---------------------------------------------------------------- status / start

def cmd_status(site, a):
    groups = {}
    for s in site.sections:
        g = groups.setdefault(group_of(s["number"]), [0, 0])
        g[0] += 1
        g[1] += site.explained(s["number"])
    for g, (total, done) in groups.items():
        mark = "done" if done == total else "part" if done else "    "
        print(f"{mark}  {g:<5} {done:>3}/{total:<3}  {site.by[g]['title']}")
    print(f"total {sum(d for _, d in groups.values())}/{len(site.sections)}")


def pdf_lines(site):
    """[(pdf page, line)] of the chapter. Uses pdftotext, which ships with Git for Windows."""
    for exe in ("pdftotext", r"C:\Program Files\Git\mingw64\bin\pdftotext.exe"):
        try:
            r = subprocess.run([exe, "-layout", "-enc", "UTF-8", str(site.repo / PDF), "-"],
                               capture_output=True)
        except FileNotFoundError:
            continue
        pages = r.stdout.decode("utf-8", "replace").split("\f")
        lines = [(p, l.rstrip()) for p, t in enumerate(pages, 1) for l in t.split("\n")]
        if len(lines) > 1000:
            return lines
    sys.exit("pdftotext not found (run from Git Bash), or it could not read the PDF")


def cmd_start(site, a):
    lines = pdf_lines(site)
    toc_end = max(i for i, (_, l) in enumerate(lines[:600]) if re.search(r"\.{5,}\s*\d+\s*$", l))
    at, prev = {}, toc_end
    for s in site.sections:
        head = re.compile(r"\s*%s\.?\s+(\S.*)$" % re.escape(s["number"]))
        for i in range(prev + 1, len(lines)):
            m = head.match(lines[i][1])
            if m and norm(m.group(1))[:12] == norm(s["title"])[:12]:
                at[s["number"]] = prev = i
                break
    starts = sorted(at.values()) + [len(lines)]
    text, bodies = Path(a.workdir) / "text", Path(a.workdir) / "bodies"
    text.mkdir(parents=True, exist_ok=True)
    bodies.mkdir(parents=True, exist_ok=True)
    tree = site.tree(a.num)
    for s in tree:
        n = s["number"]
        state = "EXPLAINED" if site.explained(n) else "to write "
        if n in at:
            end = starts[starts.index(at[n]) + 1]
            chunk = lines[at[n]:end]
            (text / f"{n}.txt").write_text("\n".join(l for _, l in chunk) + "\n", encoding="utf-8", newline="\n")
            where = f"PDF p.{chunk[0][0]}-{chunk[-1][0]}, {sum(1 for _, l in chunk if l.strip())} lines"
        else:
            up = parent_of(n)
            while up and up not in at:
                up = parent_of(up)
            where = f"no heading found in the PDF text; look in {up or 'the source link'}"
        print(f"{state}  {n:<11} {s['title']}  [{where}]")
    print(f"\n{len(tree)} pages, {sum(not site.explained(s['number']) for s in tree)} to write")
    print(f"standard text: {text}\nwrite bodies:  {bodies}")


# ---------------------------------------------------------------- extract / fields

BODY_RE = re.compile(r'<main id="main" class="lesson">.*?</h1>\n(.*?)\n<div class="source-note">', re.S)


def cmd_extract(site, a):
    out = Path(a.workdir) / "bodies"
    out.mkdir(parents=True, exist_ok=True)
    for s in site.tree(a.num):
        n = s["number"]
        m = BODY_RE.search(site.page(n).read_text(encoding="utf-8"))
        if m:
            (out / f"{n}.html").write_text(m.group(1) + "\n", encoding="utf-8", newline="\n")
        print(n, "extracted" if m else "skipped (placeholder or older page style)")


def cmd_fields(site, a):
    for f in a.files:
        src = Path(f).read_text(encoding="utf-8")
        for k, block in enumerate(re.findall(r"<pre><code>(.*?)</code></pre>", src, re.S), 1):
            print(f"\n== {Path(f).name} example {k}")
            for line in html.unescape(re.sub(r"<[^>]+>", "", block)).split("\n"):
                line = line.strip()
                if not re.match(r"[A-Z][A-Z0-9]{2}\|", line):
                    continue
                seg, *vals = line.split("|")
                # In MSH, BHS and FHS the first "|" is itself field 1.
                first = 2 if seg in ("MSH", "BHS", "FHS") else 1
                print("  " + seg, " ".join(f"{i}={v}" for i, v in enumerate(vals, first) if v))


# ---------------------------------------------------------------- build

SVG_TAGS = set("svg defs marker path g rect text tspan line circle ellipse polyline polygon title desc".split())
VOID = set("br img meta link hr input wbr col source".split())


def balance(body):
    from html.parser import HTMLParser
    stack, bad = [], []

    class P(HTMLParser):
        def handle_starttag(self, t, _):
            if t not in VOID:
                stack.append((t, self.getpos()[0]))

        def handle_startendtag(self, t, _):
            pass

        def handle_endtag(self, t):
            if stack and stack[-1][0] == t:
                stack.pop()
            elif t not in VOID:
                bad.append(f"line {self.getpos()[0]}: </{t}> does not match {stack[-1] if stack else 'anything'}")

    P().feed(body)
    return bad[:3] + [f"line {l}: <{t}> never closed" for t, l in stack[-3:]] if bad or stack else []


def validate(site, num, body):
    err = balance(body)
    svgs = re.findall(r"<svg\b.*?</svg>", body, re.S)
    ids = re.findall(r'\bid="([^"]+)"', body)
    err += [f'id "{i}" is used more than once' for i in sorted({i for i in ids if ids.count(i) > 1})]
    for k, svg in enumerate(svgs, 1):
        try:
            root = ET.fromstring(svg)
        except ET.ParseError as ex:
            err.append(f"diagram {k} is not well-formed XML: {ex}")
            continue
        err += [f"diagram {k} contains <{t}>, which is not an SVG element used here"
                for t in sorted({e.tag.split('}')[-1] for e in root.iter()} - SVG_TAGS)]
        if not root.get("aria-label"):
            err.append(f"diagram {k} has no aria-label")
    err += [f"url(#{r}) has no matching id" for r in set(re.findall(r"url\(#([^)]+)\)", body)) if r not in ids]
    err += [f"#{r} has no matching id" for r in set(re.findall(r'href="#([^"]+)"', body)) if r not in ids]
    err += [f"link to missing page {t}" for t in set(re.findall(r'href="([\d.]+\.html)"', body))
            if not (site.repo / "sections" / t).exists()]
    for part in ('<p class="lead">', '<div class="summary">', '<nav class="toc"', '<ul class="traps">',
                 '<div class="quiz">', '<section class="recap">'):
        if part not in body:
            err.append(f"missing {part}")
    return err, len(svgs)


def sidebar(site, num):
    g = group_of(num)
    pages = site.tree(g)
    if len(pages) > NAV_LIMIT:
        # Show the path to this page, with siblings and children, instead of the whole group.
        path = {num}
        while num_up := parent_of(min(path, key=len)):
            if num_up not in site.by:
                break
            path.add(num_up)
        pages = [s for s in pages if s["number"] == g or parent_of(s["number"]) in path]
    links = "".join(
        f'<a href="{s["number"]}.html"{" aria-current=" + chr(34) + "page" + chr(34) if s["number"] == num else ""}>'
        f'{s["number"]} · {esc(s["title"])}</a>' for s in pages)
    return (f'<aside class="lesson-nav"><nav aria-label="Section {g} pages">'
            f'<strong>{esc(site.by[g]["title"])}</strong>{links}</nav></aside>')


def pager(site, num):
    g = group_of(num)
    order = [s["number"] for s in site.tree(g)]
    i = order.index(num)
    b = lambda href, label: f'<a class="button" href="{href}">{label}</a>'
    prev = b(f"{order[i-1]}.html", f"Previous: {order[i-1]}") if i else b(f"../index.html#group-{g}", "Back to contents")
    if i + 1 < len(order):
        nxt = b(f"{order[i+1]}.html", f"Next: {order[i+1]}")
    else:
        nxt = b(f"{g}.html", f"Back to {g} overview") if i else ""
    return f'<nav class="lesson-pager" aria-label="Reading sequence">{prev}{nxt}</nav>'


def render(site, num, body):
    s, g = site.by[num], group_of(num)
    title = esc(s["title"])
    short = esc(SHORT.get(g, site.by[g]["title"]))
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Detailed study explanation of HL7 v2.8 Chapter 2 section {num}: {title}, with diagrams and examples.">
<title>{num} · {title} · HL7 v2.8</title>
<link rel="stylesheet" href="../catalog.css">
<link rel="stylesheet" href="../processing.css">
<link rel="stylesheet" href="../section29.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="masthead"><div class="wrap"><div class="topline"><a class="wordmark" href="../index.html">HL7 / STUDY LIBRARY</a><span>Version 2.8 · Chapter 2</span></div></div></header>
<div class="wrap">
<nav class="breadcrumb" aria-label="Breadcrumb"><a href="../index.html#group-{g}">Chapter 2 contents</a> / <a href="{g}.html">{short}</a> / {num}</nav>
<div class="lesson-layout">
{sidebar(site, num)}
<main id="main" class="lesson">
<div class="eyebrow">Section {num} · Detailed explanation</div>
<h1>{title}</h1>
{body}
<div class="source-note"><p>Based on <a href="{s['source']}">HL7 v2.8 §{num}</a> (Chapter 2: Control, Final Standard, February 2014), paraphrased. Systems, message IDs and patients in the examples are fictional teaching illustrations; the applicable message definitions and your interface specification take precedence for implementation.</p></div>
{pager(site, num)}
</main>
</div>
</div>
<footer><div class="wrap">HL7 v2.8 / Control · Section {num}</div></footer>
</body>
</html>
"""


def cmd_build(site, a):
    bodies = Path(a.workdir) / "bodies"
    ready, problems, waiting = [], 0, []
    for s in site.tree(a.num):
        n = s["number"]
        f = bodies / f"{n}.html"
        if not f.exists():
            if not site.explained(n):
                waiting.append(n)
            continue
        body = f.read_text(encoding="utf-8").replace("\r\n", "\n").strip("\n")
        err, svgs = validate(site, n, body)
        page = render(site, n, body)
        if site.explained(n) and not a.replace and site.page(n).read_text(encoding="utf-8") != page:
            err.append("this page is already explained; pass --replace to overwrite it")
        examples = body.count('class="msg"')
        print(f"{'FAIL' if err else 'ok  '} {n:<11} {svgs} diagrams, {examples} examples")
        for e in err:
            print("       -", e)
        problems += len(err)
        ready.append((n, page))
    if waiting:
        print("no body yet:", ", ".join(waiting))
    if problems:
        sys.exit(f"{problems} problem(s); nothing written")
    if not ready:
        sys.exit(f"no bodies found in {bodies}")
    if not a.dry:
        for n, page in ready:
            site.page(n).write_text(page, encoding="utf-8", newline="\n")
    print(f"{len(ready)} page(s) {'checked' if a.dry else 'written'}")


# ---------------------------------------------------------------- sync

def rewrite(path, change):
    """Edit text while keeping the file's own line endings."""
    old = path.read_bytes().decode("utf-8")
    new = change(old)
    if new != old:
        path.write_bytes(new.encode("utf-8"))
    print(f"{path.name}: {'updated' if new != old else 'already up to date'}")


def once(pattern, repl, text, what):
    text, n = re.subn(pattern, repl, text)
    if n != 1:
        sys.exit(f"expected one {what} in the page, found {n}; the site markup has changed")
    return text


def cmd_sync(site, a):
    done = {s["number"]: site.explained(s["number"]) for s in site.sections}
    count, total = sum(done.values()), len(done)

    def fix_json(t):
        for n, d in done.items():
            t = once(r'("number": "%s",\s*"title": "(?:[^"\\]|\\.)*",\s*"source": "[^"]*",\s*"available": )(?:true|false)'
                     % re.escape(n), lambda m: m.group(1) + str(d).lower(), t, f"entry for {n}")
        return t

    def fix_index(t):
        ready = '<span class="status ready">Available</span>'
        for n, d in done.items():
            flag = str(d).lower()
            if n == group_of(n):
                t = once(r'(<a class="group-link" data-number="%s" data-ready=")\w+("[^>]*>.*?<span class="label">[^<]*</span>)'
                         r'(?:<span class="status[^"]*">[^<]*</span>)?</a>' % re.escape(n),
                         lambda m: m.group(1) + flag + m.group(2) + (ready if d else "") + "</a>", t, f"group link {n}")
                kids = [k for k in done if k.startswith(n + ".")]
                label = f"{len(kids)} subsection{'' if len(kids) == 1 else 's'}"
                if kids and d and all(done[k] for k in kids):
                    label += " · All available"
                t = once(r'(id="group-%s".*?<span class="group-count">)[^<]*' % re.escape(n),
                         lambda m: m.group(1) + label, t, f"group count {n}")
            else:
                t = once(r'<li class="row( deep)?(?: ready)?" data-number="%s" data-ready="\w+">(.*?)<span class="status[^"]*">[^<]*</span>'
                         % re.escape(n),
                         lambda m: f'<li class="row{m.group(1) or ""}{" ready" if d else ""}" data-number="{n}" data-ready="{flag}">'
                                   + m.group(2) + (ready if d else '<span class="status">Not added</span>'), t, f"row {n}")
        t = once(r"<strong>\d+ <span>explanations available", f"<strong>{count} <span>explanations available", t, "counter")
        t = once(r'(<div class="bar"><i style="width:)[\d.]+%', lambda m: f"{m.group(1)}{count / total * 100:.2f}%", t, "progress bar")
        return once(r"\d+ section pages · \d+ available", f"{total} section pages · {count} available", t, "results line")

    rewrite(site.repo / "sections.json", fix_json)
    rewrite(site.repo / "index.html", fix_index)
    rewrite(site.repo / "catalog.js",
            lambda t: once(r"\d+ section pages · \d+ available", f"{total} section pages · {count} available", t, "results line"))
    print(f"{count} of {total} pages explained")


# ---------------------------------------------------------------- live

def cmd_live(site, a):
    lf = lambda b: b.replace(b"\r\n", b"\n")
    todo = {f"sections/{s['number']}.html" for s in site.tree(a.num) if site.explained(s["number"])} | {"index.html"}
    deadline = time.time() + 300
    while True:
        for p in sorted(todo):
            try:
                req = urllib.request.Request(f"{LIVE}{p}?t={int(time.time())}", headers={"Cache-Control": "no-cache"})
                if lf(urllib.request.urlopen(req, timeout=20).read()) == lf((site.repo / p).read_bytes()):
                    todo.discard(p)
            except OSError:
                pass
        if not todo:
            return print("live site matches the local pages")
        if time.time() > deadline:
            sys.exit(f"still not live after 5 minutes: {', '.join(sorted(todo)[:5])}")
        time.sleep(15)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=Path(__file__).resolve().parents[4])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("status", "sync"):
        sub.add_parser(name)
    for name in ("start", "extract", "build"):
        p = sub.add_parser(name)
        p.add_argument("num")
        p.add_argument("workdir")
        if name == "build":
            p.add_argument("--dry", action="store_true")
            p.add_argument("--replace", action="store_true")
    sub.add_parser("live").add_argument("num")
    sub.add_parser("fields").add_argument("files", nargs="+")
    a = ap.parse_args()
    globals()["cmd_" + a.cmd](Site(a.repo), a)


if __name__ == "__main__":
    main()
