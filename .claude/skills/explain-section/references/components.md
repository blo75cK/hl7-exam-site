# Lesson body components (from section 2.10)

A body file starts with the `lead` paragraph and ends with the `recap` section. `section.py build` adds everything around it. The styles already exist in the site's CSS, so do not add `<style>` blocks or new classes.

Contents: skeleton · text components · example messages · diagrams · colours · common faults

## Skeleton

```html
<p class="lead">One sentence with the point of the section.</p>
<div class="summary">The whole section in one paragraph, with <b>exam keywords</b> in bold and <code>MSH-13</code> as code.</div>
<nav class="toc" aria-label="On this page"><strong>On this page</strong><ol><li><a href="#why">Why it exists</a></li><li><a href="#traps">Common exam traps</a></li><li><a href="#quiz">Check yourself</a></li></ol></nav>

<h2 id="why"><span class="n">1 · Reason</span>Why it exists</h2>
<p>…</p>

<h2 id="traps"><span class="n">2 · Watch out</span>Common exam traps</h2>
<ul class="traps"><li><strong>“A wrong statement, in quotes.”</strong> No — the correction.</li></ul>

<h2 id="quiz"><span class="n">3 · Practice</span>Check yourself</h2>
<div class="quiz"><details><summary>Question?</summary><p>Answer.</p></details>
<details><summary>Question?</summary><p>Answer.</p></details></div>

<section class="recap"><h2>Remember for the exam</h2><ul><li><strong>Keyword:</strong> fact.</li></ul></section>
```

Every `h2` has an `id`, a small numbered label in `span.n`, and an entry in the `toc`.

## Text components

```html
<div class="std"><span class="label">What the standard says (paraphrased)</span><p>…</p></div>

<div class="callout"><strong>Heading</strong><p>…</p></div>          <!-- blue: explanation -->
<div class="callout green">…</div>  <!-- good practice -->
<div class="callout amber">…</div>  <!-- caution, slips in the standard -->
<div class="callout red">…</div>    <!-- danger -->
<div class="callout purple">…</div> <!-- aside -->

<div class="cards"><div class="card green"><h3>Title</h3><p>…</p></div><div class="card amber">…</div></div>

<div class="table-scroll"><table><thead><tr><th>…</th></tr></thead><tbody><tr><td>…</td></tr><tr class="hl"><td>highlighted row</td></tr></tbody></table></div>

<span class="code ok">AA</span> <span class="code err">AE</span> <span class="code rej">AR</span> <span class="code commit">CA</span>
```

Always wrap tables in `table-scroll`. Link to other sections as `<a href="2.10.1.html">§2.10.1</a>`; the most specific page is best (`2.5.3.html`, not `2.5.html`).

## Example messages

```html
<div class="msg"><div class="cap">ADT^A31 — full list without M</div><pre><code><span class="s">MSH</span>|^~\&amp;|MPI|CITYHOSP|EHR|CITYHOSP|20261206141500||ADT^A31^ADT_A05|MPI-3044|P|2.8
<span class="s">PID</span>|1||1234567^^^^MRN
<span class="c">a comment line in plain words</span>
<span class="s">PD1</span>|<span class="k">S</span></code></pre></div>
```

`s` is the segment name, `k` the value the lesson is about, `m` a message or control ID, `c` a comment. Write `&` as `&amp;`. Keep `<pre><code>` and `</code></pre>` exactly like this, because `section.py fields` looks for them. Explain below the message which field holds what.

Inline code does not wrap on a phone. Put `<wbr>` after a separator in any inline message longer than about 35 characters, or use a `msg` block.

## Diagrams

```html
<figure class="diagram"><div class="diagram-scroll"><svg viewBox="0 0 760 230" role="img" aria-label="What the picture shows, in words" xmlns="http://www.w3.org/2000/svg" font-family="system-ui,Segoe UI,Arial,sans-serif"><defs><marker id="r1a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#56677b"/></marker></defs>
<rect x="20" y="20" width="160" height="44" rx="8" fill="#edf5ff" stroke="#145bb0"/><text x="100" y="48" font-size="14" font-weight="700" fill="#145bb0" text-anchor="middle">PD1|S~M</text>
<line x1="100" y1="66" x2="100" y2="92" stroke="#56677b" stroke-width="1.8" marker-end="url(#r1a)"/>
</svg></div><figcaption>Figure 1 · What it shows, and the point to take away.</figcaption></figure>
```

- `viewBox` is 760 wide; choose the height to fit.
- Only SVG elements inside `<svg>`. An HTML tag such as `<b>` ends the drawing in the browser. Use `<tspan font-weight="700">`.
- Marker `id`s must be unique on the page. One marker per arrow colour.
- Message text uses `font-family="ui-monospace,Consolas,monospace"`.
- SVG text does not wrap. Allow about 0.6 × font size per character (0.75 for bold capitals with letter spacing), and split long text over several `<text>` elements 16 apart.
- Font sizes: 13–14 for headings, 11–12.5 for labels. Nothing under 11.
- Later elements are drawn on top. Draw arrows after the boxes they might cross, or route them around.

Forms that worked in 2.10: messages exchanged between two systems and a decision table (2.10.1), fragments joined back into one message (2.10.2.1), a syntax tree and a parsing loop (2.10.3.0), a series of messages with the receiver's state after each (2.10.4.1.1), several inputs and their outcomes side by side (2.10.5), a map of the subsections (2.10).

## Colours

| Meaning | Line or text | Background |
|---|---|---|
| Main system, dark box with white text | `#12273e` | |
| Message, normal flow | `#145bb0` | `#edf5ff` |
| Success, accepted | `#146849`, `#26855e` | `#eaf7ef` |
| Caution, waiting | `#855000`, `#c98400` | `#fff6df` |
| Error, deleted | `#a33241` | `#fceef0` |
| Second system, identifiers | `#6940a5` | `#f4effc` |
| Neutral text, arrows | `#56677b` | `#eef1f5` |
| Neutral border | `#9fb1c4` | `#f8fafc` |

Do not rely on colour alone. Label the outcome as well.

## Common faults

All of these happened while 2.10 was written:

- A label ran past the edge of its box, or under a box drawn later.
- Arrows disappeared behind a note placed between two systems.
- `<b>` inside a diagram broke the page.
- An MSH field was counted from the wrong separator.
- PV1 was listed before PD1, copied from the standard's shorthand example; the message structure has PD1 first.
- Codes from an external system were written from memory instead of from the text.
