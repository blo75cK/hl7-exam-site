// Run inside a page of the locally served site. Defines:
//   await layoutCheck(['2.11', '2.11.1'])  -> problems per page, "ok" when there are none
//   await gallery('2.11')                  -> replaces the page with that page's diagrams, for screenshots
(() => {
  const load = (num, width) => new Promise(done => {
    const f = document.createElement('iframe');
    f.style.cssText = `width:${width}px;height:900px`;
    f.onload = () => done(f);
    f.src = `/sections/${num}.html?t=${Date.now()}`;
    document.body.appendChild(f);
  });
  const short = t => t.textContent.trim().slice(0, 40);
  // How far two boxes overlap, horizontally and vertically.
  const overlap = (a, b) => [
    Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x),
    Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y)];

  function checkSvg(svg, name, win, out) {
    const vb = svg.viewBox.baseVal;
    const texts = [...svg.querySelectorAll('text')].map(t => ({ t, b: t.getBBox() }));
    const rects = [...svg.querySelectorAll('rect')].map(r => r.getBBox());
    const shapes = [...svg.querySelectorAll('rect,circle,ellipse,polygon')]
      .filter(e => !e.closest('defs') && win.getComputedStyle(e).fill !== 'none');
    texts.forEach(({ t, b }, i) => {
      if (b.x < vb.x - 1 || b.y < vb.y - 1 || b.x + b.width > vb.x + vb.width + 1 || b.y + b.height > vb.y + vb.height + 1)
        out.push(`${name}: "${short(t)}" is outside the drawing`);
      // The box a label belongs to is the smallest one around the point where the label is anchored.
      const anchor = win.getComputedStyle(t).textAnchor;
      const x = anchor === 'middle' ? b.x + b.width / 2 : anchor === 'end' ? b.x + b.width - 1 : b.x + 1;
      const y = b.y + b.height / 2;
      const box = rects.filter(r => x >= r.x && x <= r.x + r.width && y >= r.y && y <= r.y + r.height)
        .sort((p, q) => p.width * p.height - q.width * q.height)[0];
      if (box && (b.x < box.x - 2 || b.x + b.width > box.x + box.width + 2))
        out.push(`${name}: "${short(t)}" runs ${Math.round(Math.max(box.x - b.x, b.x + b.width - box.x - box.width))}px past its box`);
      for (const s of shapes) {
        if (!(t.compareDocumentPosition(s) & Node.DOCUMENT_POSITION_FOLLOWING)) continue;
        const [w, h] = overlap(b, s.getBBox());
        if (w > 2 && h > 3) out.push(`${name}: "${short(t)}" is covered by a <${s.tagName}> drawn after it`);
      }
      for (const o of texts.slice(i + 1)) {
        const [w, h] = overlap(b, o.b);
        if (w > 3 && h > 4) out.push(`${name}: "${short(t)}" overlaps "${short(o.t)}"`);
      }
    });
    // Arrows that pass behind a box: sample points along each line that has an arrowhead.
    svg.querySelectorAll('[marker-end],[marker-start]').forEach(line => {
      if (!line.getTotalLength) return;
      const len = line.getTotalLength();
      const pts = Array.from({ length: 41 }, (_, k) => line.getPointAtLength(len * k / 40));
      for (const s of shapes) {
        if (!(line.compareDocumentPosition(s) & Node.DOCUMENT_POSITION_FOLLOWING)) continue;
        const r = s.getBBox();
        const hidden = pts.filter(p => p.x > r.x + 2 && p.x < r.x + r.width - 2 && p.y > r.y + 2 && p.y < r.y + r.height - 2).length;
        if (hidden > 1) out.push(`${name}: an arrow passes behind the <${s.tagName}> at ${Math.round(r.x)},${Math.round(r.y)}`);
      }
    });
  }

  window.layoutCheck = async nums => {
    const res = {};
    for (const num of nums) {
      const out = [];
      const wide = await load(num, 1280);
      const svgs = [...wide.contentDocument.querySelectorAll('figure.diagram svg')];
      svgs.forEach((svg, i) => checkSvg(svg, `diagram ${i + 1}`, wide.contentWindow, out));
      wide.remove();
      const phone = await load(num, 375);
      const d = phone.contentDocument, limit = d.documentElement.clientWidth;
      d.querySelectorAll('details').forEach(x => { x.open = true; });
      if (d.documentElement.scrollWidth > limit + 1) out.push('phone: the page scrolls sideways');
      [...d.querySelectorAll('main *')]
        .filter(e => !e.closest('pre,.table-scroll,.diagram-scroll') && e.getBoundingClientRect().right > limit - 10)
        .slice(0, 3).forEach(e => out.push(`phone: <${e.tagName.toLowerCase()}> "${short(e)}" is too wide`));
      phone.remove();
      res[num] = out.length ? out : `ok (${svgs.length} diagrams)`;
    }
    return res;
  };

  window.gallery = async num => {
    const f = await load(num, 1280);
    const figs = [...f.contentDocument.querySelectorAll('figure.diagram')].map(x => x.outerHTML);
    document.body.innerHTML = `<main class="lesson" style="padding:12px">${figs.join('')}</main>`;
    window.scrollTo(0, 0);
    return `${figs.length} diagrams, page height ${document.documentElement.scrollHeight}px`;
  };
  return 'ready';
})()
