---
name: explain-section
description: Write, build, check and publish the detailed lesson pages for an HL7 v2.8 Chapter 2 section on this study site, covering the section and every subsection with diagrams, example messages, exam traps and a quiz, in the style of section 2.10. Use this whenever the user asks to explain, add, write, continue or redo a section or subsection for the site (for example "explain section 2.11", "do the same for 2.14.9", "next section", "add 2.7 to the site"), even if they do not mention diagrams, GitHub or publishing. Not for a quick question about HL7 that only needs an answer in chat.
argument-hint: "[section number, e.g. 2.11] [optional: draft, redo, focus ...]"
---

# Explain a section of the HL7 study site

Request: $ARGUMENTS

The user is preparing for the HL7 v2.8 exam and reads these pages to learn. The job is to turn a section of the standard, and **every one of its subsections**, into lesson pages with diagrams and examples, then put them live. The user set this process up so they would not have to repeat it: carry it through to the published site without stopping for approval. If they say "draft" or "don't push", stop before publishing.

**Section 2.10 is the only reference for style and depth.** Pages outside 2.10 were written differently, so do not copy from them.

If no section number is given, run `status`, pick the next unfinished section in order, and say which one you chose.

## Tools

Run these from the repository root in the Bash tool. `$W` is a new folder in your scratchpad, such as `<scratchpad>/explain-2.11`.

```bash
T=.claude/skills/explain-section/scripts/section.py
python $T status              # what is explained and what is not
python $T start 2.11 $W       # standard text to $W/text, list of pages to write
python $T fields $W/bodies/2.11.html   # example messages decoded into numbered fields
python $T build 2.11 $W --dry # validate only; without --dry it writes sections/*.html
python $T sync                # refresh index.html, sections.json, catalog.js
python $T live 2.11           # wait until the live site serves the new pages
python $T extract 2.11 $W     # get bodies back out of finished pages, to edit them
```

The scripts own everything repetitive: page header, sidebar, breadcrumb, previous/next buttons, source note, availability marks and counters. You write only the lesson body. Do not edit `index.html`, `sections.json` or `catalog.js` by hand.

## 1. Prepare

1. `git status` and `git pull --ff-only`. If there are changes you did not make, leave them alone and keep them out of your commit.
2. Run `start`. It lists every page with its state and saves the text of the standard.
3. Read all the text files before writing anything: subsections refer to each other, and the overview page has to describe the whole.
4. Read [references/components.md](references/components.md) and the body of one 2.10 page that resembles what you are about to write. Good models: `sections/2.10.html` (overview of a group), `sections/2.10.1.html` (rules shown as timelines), `sections/2.10.2.1.html` (procedure with worked messages), `sections/2.10.5.html` (compact topic).

About the standard's text:
- The PDF also contains study notes added in the margin, mostly around 2.5.5, and the text extraction mixes them into the sentences. They are not the standard. When text looks interleaved or a heading was not found, open those PDF pages with the Read tool and look.
- Pages ending in `.0` (such as "MSH field definitions") have no heading of their own in the PDF. Their material is the attribute table in the parent section.
- If something is still unclear, each section's `source` link in `sections.json` points to the online copy.

**Large sections.** Beyond about 20 pages, work one subsection at a time (for example 2.14.9, not 2.14) and publish each one before the next, so finished work is never at risk. If the user named the large section itself, start with its first unfinished subsection and tell them what remains.

**Pages already explained.** Leave them as they are unless the user asked to redo them. `build` refuses to overwrite them without `--replace`.

## 2. Write the bodies

Write one file per page, `$W/bodies/NUM.html`, saving each as soon as it is finished. The outline that worked for 2.10:

1. `lead`: one sentence with the point of the section.
2. `summary`: the whole section in one paragraph, with exam keywords in bold.
3. `toc`: links to the numbered headings below.
4. The explanation: why the thing exists, the rules, how it works step by step, examples, and comparison with what it is easily confused with.
5. `traps`: wrong statements an exam might offer, each with the correction.
6. `quiz`: questions with hidden answers.
7. `recap`: "Remember for the exam".

Let the material set the length. The 2.10 pages run from 1,000 to 2,300 words, with 2 to 6 diagrams, 1 to 7 messages, 4 to 6 traps and 4 to 6 questions. A section that is two lines long in the standard, such as a single field definition, deserves a short page: what it is for, its data type and table, one example in context and a small diagram. Do not pad it.

**Diagrams** should explain something words do poorly: a sequence between systems, the state before and after, a structure, a decision. Aim for at least one on every page. Skip it only when there is truly nothing to draw.

**Accuracy matters more than anything else here**, because the user will learn mistakes as facts:
- Everything stated as a rule must be in the standard's text you read. Paraphrase it in the `std` box, and quote only short phrases. Mark your own advice as advice.
- Run `fields` on every body and compare each number with what the page says. Miscounted separators are the easiest mistake to make. In MSH, BHS and FHS the first `|` is itself field 1.
- Example messages use version 2.8, the correct message structure and segment order, and invented patients, systems and IDs. Use local codes instead of recalling LOINC, SNOMED or CPT codes from memory.
- When the standard contradicts itself or has a wrong cross-reference, say so on the page and give the correct one. That is useful to someone studying it.
- Reuse one scenario across related pages where it fits, so the reader does not have to learn a new cast each time.

## 3. Build and check

1. `build NUM $W --dry`, fix what it reports, then `build NUM $W`. It checks for unbalanced HTML, broken diagrams, dead links and missing parts.
2. `sync`.
3. Start the `site` server with the Browser pane's `preview_start` (it is defined in `.claude/launch.json`), open any page, and run this with `javascript_tool`:

   ```js
   eval(await (await fetch('/.claude/skills/explain-section/scripts/layout-check.js', {cache: 'no-store'})).text());
   await layoutCheck(['2.11', '2.11.1'])
   ```

   It reports labels that overlap, are hidden or run out of their box, arrows that pass behind boxes, and anything too wide for a phone. Fix every finding in the body, rebuild, and run it again.
4. Look at every diagram yourself. `await gallery('2.11')` shows all of a page's diagrams together; take screenshots, scrolling as needed, then navigate to the next page. The automatic check knows nothing about meaning: look for arrows pointing at the wrong thing, crowded labels and drawings that do not match the text.
5. Open one finished page normally and the home page, and confirm that both look right. Stop the server.

If no browser is available, say in the report that the visual check was not done.

## 4. Publish

Commit only the files this work changed, on `main`, then push. GitHub Pages publishes from there.

```bash
git add index.html sections.json catalog.js sections/2.11*.html
git commit    # "Explain section 2.11 (local extension) with diagrams", then a short list of what was added
git push -u origin main
python $T live 2.11
```

`sections/2.1*.html` would also match 2.10 to 2.18, so check `git status` before committing. Use the commit attribution your session instructions give. "LF will be replaced by CRLF" warnings are harmless. `live` waits up to five minutes; if it times out, report that instead of claiming the pages are live.

## 5. Report

Keep it short: the live link, what each page covers in a line, slips found in the standard, anything not checked or left out, and which section comes next.
