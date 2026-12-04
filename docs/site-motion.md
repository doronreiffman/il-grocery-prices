# The site's motion: "Moves like paper" (design, q62)

**Grade (the look's, `docs/site-look.md` line 3):** "a portfolio piece for job applications at production quality: professional, elegant and impressive at first glance; accessible (WCAG 2.2 AA in both themes); fast; light and dark; phone and desktop".

**Status:** the owner's picks of 4 December 2026, made on the demos ("The owner's picks", at the end). Nothing is built. The build amends `docs/site-look.md` as "What changes in `docs/site-look.md`" says.

### The idea

The look already says what the site is made of: a supermarket's printed things. Motion follows the same idea. Things move the way those paper things do, and in no other way.

- A line is **traced**: drawn once, first tracked day to today, in the order the days happened.
- A coloured label is **pressed on**, as a sale sticker is stuck on a shelf edge. A plain white label is not a sticker and does not move.
- What a shopper picks up is **carried**: the thing tapped travels to the next page.
- One thing answers a touch: a finger on the chart **reads** any day's price.

What makes a site look generic is the same few moves on everything: blocks fading up on scroll, cards lifting under the pointer, numbers counting up, loaders shimmering. None is here. The rules:

- Nothing fades in from nowhere or floats up.
- Nothing loops, pulses or bounces.
- Each thing moves once.
- Nothing moves on scroll but a chart's one drawing.
- Nothing lasts longer than 1.4 seconds.
- The answer (the label, the price) is readable from the first frame.

### The four moments

| Moment | Quiet | Noticeable | Picked (the owner, 2026-12-04) |
|---|---|---|---|
| 1. Trace (the owner's pick) | the line appears left to right in 0.6 s; today's dot and price then appear | 1.2 s behind a thin upright hairline; when it arrives, today's dot is pressed on and the price written | noticeable |
| 2. Press | a Deal or No deal label, and the headline's two labels, settle from 3% large in 0.16 s | the label is slapped on: 5% large, 1.5° askew, flat in 0.24 s; on the front page DEAL, then NO DEAL 0.16 s later | quiet on product labels; on the front page's headline a stronger slap than noticeable (below) |
| 3. Carry | the page changes in place in 0.15 s under a header that holds still | also: the product's name and its small green label travel from the store's list to the product page (0.3 s), and back on Back | noticeable, built last |
| 4. Read any day | hairline and a spot on the line; the figure at the line's end becomes that day's, at its own height | hairline and spot; a small label rides above the finger: "17 Nov · ₪19.90 on sale" | in, noticeable (the owner lifted the non-goal) |

**1. Trace.**
- *For a shopper:* the eye is led along the month and lands on today, where the drop is. The label above already gave the answer, so nobody waits for it.
- *How:* the usual trick (animating a stroke's dashes) was set aside. The line is up to four paths, two already dashed, and `site-look.md:549` lists dashes under `non-scaling-stroke` as still to be checked across browsers.
- Instead the price paths move into their own stretching SVG (`svg.pen`) inside `div.trace`, which lies over the grid and cuts at its left and right edges. `div.trace` slides in from the left while `svg.pen` slides the other way by the same amount, so the line stands still and only the cut moves.
- That is two `transform` animations on ordinary boxes; no stroke, dash or `viewBox` is touched. The hairline is `div.trace`'s own right edge.
- The script hides a chart's line ("arms" it) only when the shopper is not already looking at it. It lets it go when six tenths of the chart are on screen, or after any part has stayed on screen for a second.
- With the script blocked, in print, or with reduce motion on, the chart is simply there. This keeps `store-first.md:39`: no fact needs the script.
- *Checked:* the last frame equals the still chart pixel for pixel, on three charts, in both strengths.
- *Cost:* 115 bytes more a chart in the page; rules 129 + 458 (quiet) or 129 + 872 (noticeable) bytes; script about 1,650 bytes.

**2. Press.**
- *For a shopper:* the verdict lands like the thing it is; white "No sale today" stays still, so movement itself says "sticker".
- *How:* stylesheet only, one `transform` animation; no script, no markup. The first frame stays inside the page's gutters (no sideways scroll at 320, 390 or 1,280).
- A label that Carry brought is not pressed again.
- *Cost:* 162 to 433 bytes of rules.
- *The headline's stronger slap* (the owner's pick, over noticeable): on the front page, DEAL lands from 5° anticlockwise and 16% large, NO DEAL from 4° clockwise and 16% large 0.22 s later, each flat in 0.3 s, with noticeable's easing. At that size a first frame can reach past the page's gutters: the demo clips the page's sideways overflow (`overflow-x: clip` on the body). The build measures sideways scroll at 320, 390 and 1,280 pixels and keeps it at zero (UNVERIFIED whether the clip is needed, and whether it is enough).

**3. Carry.**
- *For a shopper:* the thing tapped is visibly the thing that opens.
- *How:* the browser's own page-to-page transition (`@view-transition{navigation:auto}`). Browsers without it change pages as today.
- Noticeable needs about 1,600 bytes of script: on a tap, the row's name and badge are named so the browser pairs them with the product page's name and label.
- *The real cost:* the product page must be arranged by the script before its first frame. The one script tag would gain `blocking="render"`: 17 bytes on every page, a change to `shell.py`'s `SCRIPT_TAG` and to the site check's exact-form rule (`check.py:26`).
- The owner did not pick page-to-page when first offered; on the demo the owner picked it, noticeable (2026-12-04). It is still the last step, and can be dropped whole.

**4. Read any day.**
- *For a shopper:* "what did it cost on the 12th?" is the question the chart raises and cannot answer today.
- *How:* each plot carries its days' exact prices as short runs (`data-days="2026-11-01 22:129.90 11:109.90s"`, 36 to 59 bytes a chart in the demo).
- The script adds a hairline, a spot and an invisible range control. Arrow keys work and a screen reader hears "29 Nov: ₪19.90, on sale".
- A tap works as well as a drag; the reading stays 2.5 s after the finger lifts. Up-and-down scrolling stays the page's.
- Nothing in it is animated, so reduce motion leaves it on.
- *Cost:* 635 or 991 bytes of rules, about 6,100 bytes of script, and new shopper words (below).

**Why these recommendations.** Trace is the owner's pick and the one place a hiring reader sees the idea; the hairline and pressed dot make it a signature, not a fade. If 1.2 s feels slow in the hand, it is one number. A product label is seen many times a visit, so its press stays quiet; the headline is seen once and is the first glance, so it gets the slap. Read's riding label sits above the finger, where a finger does not cover it.

**New words a shopper would see (drafts for the owner), all in Read:**
- "17 Nov · ₪19.90 on sale"
- "today · ₪13.90"
- "no price that day"
- "on sale, price not read" (the chart key's own words)
- the spoken name "Price on a day"

No headline or label elsewhere changes.

### Constraints, and how each is held

- **The chart rule:** nothing new is drawn at rest. One step line, a sale a drop in it, the ₪ axis, the dates, today's price at the end; no second series.
- **Reduce motion:** every rule that moves anything sits in one `@media screen and (prefers-reduced-motion:no-preference)`, and the script asks the same setting before arming a chart.
- **Cheap properties:** every keyframe changes `transform` or `opacity` only. One caveat: in noticeable Trace, the dot's press and the price's fade are on elements inside the 64 by 224 pixel today column's SVG. A browser may repaint that column for 0.2 s instead of moving a layer (UNVERIFIED either way). Quiet fades the whole column as one box.
- **Hebrew and width:** the pages stay English with right-to-left names. The trace follows the days, left to right as built; a carried name is left-aligned on both pages. No sideways scroll at 320, 390 or 1,280.
- **Contrast:** no new colour pair. Hairline, spot and riding label are ink on paper; "on sale" is the sale green on paper (5.44 and 10.95, already in the table).
- **Storage:** none added. Nothing is sent anywhere.
- **Dependencies:** none.

### What changes in `docs/site-look.md`

- **Line 188** becomes: "**Motion.** A chart's line is traced once, first day to today, when the chart comes on screen. A Deal's or No deal's label and the headline's two labels are pressed on when their page opens. What a shopper taps is carried to the next page. Only `transform` and `opacity` change, inside `@media screen and (prefers-reduced-motion:no-preference)`. Nothing loops, nothing answers hover, nothing lasts longer than 1.4 seconds. With the setting on, in print, or with the script blocked, every page is the still page, whole."
- **Line 71** loses "animation", and "Tap or hover on the chart" with it, Read being picked (with `store-first.md:26`).
- **Line 244, its markup sample and test 4 (line 447):** five SVGs, two with a `viewBox` (the lines' and the pen's), neither holding text.
- **Line 453:** the stylesheet's cap rises from 22,000 to 25,500 (the owner, 2026-12-04).
- **The appendix and its byte line (567).**
- **The project's look rule** gains one clause: motion only as that section allows.
- The scanner's view stays still (`barcode-scanner.md:30`).

### Bytes

| | Today | Trace noticeable + Press as recommended | All four as recommended |
|---|---|---|---|
| `look.css` | 21,936 (5,524 gzipped) | 23,411 | 24,882 (6,238 gzipped) |
| `search.js` | 28,111 (9,495 gzipped) | about 29,800 | about 37,500 (about 2,840 more gzipped) |
| A product page | | +115 a chart | +115 and 36 to 59 a chart; +17 a page |

- The stylesheet has about 20 bytes of room under its 22,000 cap (`tests/test_assets.py:162`). Any choice raises the cap: 24,000 for the first step, 25,500 for all.
- The largest fetched page, nine charts and 31,781 bytes, would be about 33,300 against the 45,000 line. The golden build's own test settles the real largest.
- No new file, no new request.

### Monthly cost

Storage only. At most 9 charts on 25,810 pages is 26.7 MB more a morning for Trace, 0.8 GB over the 30 days of old versions: under $0.02 a month. Read's day prices add under $0.01. Rates are `site-look.md:481`'s, unverified there. Nothing changes in CloudFront or Lambda that was measured.

### Tests and planted bugs (the build's)

- **Stylesheet.** `tests/test_look.py:329` (no motion) is replaced by tests that:
  - put every `animation` and `@keyframes` inside the one media rule;
  - allow only `transform` and `opacity` in a keyframe;
  - allow no `transition` and no `infinite`;
  - cap delay plus duration at 1.4 s;
  - require the cut's two halves to share duration, delay and easing;
  - require every rule that hides anything to start at `.arm`.
- **Chart (`chart.py`).** Which paths go in which SVG; one `aria-label`; equal `viewBox`es.
- **Script (the Node harness).** Not armed with reduce motion on, with no observer, or when already painted and on screen; goes at six tenths, or after a second partly on screen; goes once.
- **Planted bugs,** one per rule: the media rule removed; a keyframe moving `width`; a duration mismatch; `.now{opacity:0}` without `.arm`.
- **Build mechanics.** The golden pages are repinned. `search.js` is edited around NORMALIZE by script. `search.js` and `scan.js` share one global scope, so new names must not collide.

### Build order

1. Trace and Press: the stylesheet, the chart's markup, about 1,650 bytes of script.
2. Read (the owner lifted the non-goal, 2026-12-04).
3. Carry, with the script tag change.

Each step is its own deploy.

### Rules argued against, and the owner's decisions (2026-12-04)

- **`store-first.md:26`, "Tap or hover on the chart" a non-goal** (owner, 2026-11-11, "fine for version one"). It is the most useful of the four to a shopper and the only one a hiring reader can play with. Proposed: lift it for Read. The demo shows it; nothing is built. **Decided: lifted.**
- **The stylesheet under 22,000 bytes** (`site-look.md:453`). Motion rules must be there at first paint, so a second stylesheet on a tap (the scanner's way) cannot carry them. Proposed: raise the cap. **Decided: 25,500 bytes.**
- **The one script tag's exact form** (`check.py:26`). Carry needs `blocking="render"`. Proposed: change it only if Carry is picked. **Decided: changed, Carry being picked.**
- **"Transform and opacity only"** (a constraint the design was given). Followed. A cheaper markup for Trace (a `<g>` and an animated `clip-path`, about 18 bytes a chart in place of 115) was set aside because it moves a property that constraint rules out. Worth the owner's or builder's second look if page bytes matter more.

### Not proposed

- Search results settling and fold-outs opening (offered, not picked; a fold-out's height is not a cheap property).
- Hover lifts, counting numbers.
- Sound or vibration on a scan (`barcode-scanner.md:28` rules them out).
- Any tilt at rest.

### The owner's picks (2026-12-04, on the demos)

1. Trace: noticeable.
2. Press: quiet on product labels; on the front page's headline the stronger slap (section "2. Press"), over noticeable.
3. Read any day: in; the non-goal of `store-first.md:26` and `site-look.md:71` lifted.
4. Carry: in, noticeable, built last.
5. The stylesheet's cap: 25,500 bytes.

Still open: Read's new shopper words (drafts above), for the owner's read; every duration and easing is one number, tuned by the owner's eye on the built pages.
