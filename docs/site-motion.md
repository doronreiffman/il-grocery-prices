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

Round 2, the small touches (the reviewer's F1 to F10 below, picked on demos, 2026-12-04): kept F1 the shelf rail, bold; F2 search that sets type, quiet; F3 the back of the ticket, bold; F6 the scanner's quiet lock, bold; F8 a blank slip, quiet. Dropped: F4 and F5 (the owner's slap and Trace stay), F7, F9 and F10. Round 3, bolder ideas (B1 to B10 below), is being demoed.

Still open: Read's new shopper words (drafts above), for the owner's read; every duration and easing is one number, tuned by the owner's eye on the built pages.

## Review findings

Reviewed against `4e662ee`, the demo source and `ship/measure.py`. The demo server answered. The live front page, [Rami Levy store page](https://d153udx05irk2f.cloudfront.net/store/ramilevy.html), and product pages `7290005020353`, `7290011499365` and `7290008409582` were inspected in headless Chrome 158 at phone width, with prices dated 3 December 2026. The front already has a recognisable green/yellow headline and nine shelf labels; the store page puts search before a dense, useful deals list; the product pages lead with the store-specific answer and have two, nine and eight charts in their HTML, respectively. The chart is below that answer, not the first thing a phone visitor sees. The checks below include frozen frames and one automated navigation round trip. They do not establish how the motion feels or what a real phone, Safari, Firefox or a screen reader will do.

### Critical

- **C1. Read makes new price facts script-only** (“Read any day”, “Constraints”; `store-first.md:39`, `shopper-site.md:54`). An exact price on an arbitrary day is not recoverable from the current rounded SVG heights or the Lowest/Highest/Today table. A `data-days` attribute puts the bytes in the document but does not make them readable with the script blocked. The owner lifted the chart-tap non-goal, not the no-facts-behind-script rule. Specify a readable, build-rendered equivalent, for example a native fold-out of dated price runs, and include it in the byte budget; or obtain an explicit change to the no-script rule. Do not start Read on the assumption the tap decision covers both.
- **C2. The Trace build would break existing chart tests beyond the stated shape test** (“What changes”, “Tests”, step 1). `tests/test_chart.py:351–363` requires four SVGs and one scaled SVG, but `:366–378` and the later price/gap tests also fetch `paid`, `sale`, `gap` and `unread` from `lines` directly. Update the helpers and assertions to inspect the right layers, preserving geometry, order and price cases; a new markup test plus a golden repin does not fix those failures. Update their planted bugs, too.
- **C3. A literal “every rule that hides anything starts at `.arm`” cannot pass the proposed stylesheet** (“Tests”, lines 116–124). The hairline is normally `opacity:0` under `.trace::after`; Read's input is transparent under `.plot .days`; existing site rules already hide content for print and responsive layout, and some hiding comes from keyframes and `backwards` fill. Define the invariant as “no selector or animation can hide meaningful chart data before successful arming, or in any still fallback,” and test computed visibility as well as CSS structure. Conversely, an `.arm` prefix alone does not make a rule safe.
- **C4. The Carry tag change is not just the shell and site check** (“Carry”, “Rules argued against”, step 3). `shell.py:52,80` writes the tag; the checker at `check.py:331–333` already imports that constant (the prose at `:26–29` spells out the old form). `tests/test_shop_pages.py:58,625–628`, `tests/test_product.py:985`, and `tests/test_golden_90.py:267–268` separately pin the literal old tag. The wrong-depth mutation at `scripts/mutation_check.py:3686` has the old form in its replacement. Updating only the stated files and repinning the golden hashes leaves tests failing or exercising the wrong rule. The checker presently strips *all* copies of the correct tag and rejects remaining `<script`s; it does not enforce presence or uniqueness. If the requirement is exactly one, cover missing and duplicate tags explicitly, without weakening the depth, origin or extra-script checks.

### Significant

- **S01. The split chart is not pixel-identical to today's still chart** (Trace, line 41; `look.css:11,148–155`; demo `motion.css:12–13`). Both SVGs have the same `viewBox`, but `.lines` has a 1px bottom border under `border-box`, yielding a 199px drawing area; `.pen` has 200px. Chrome measured vertical scale factors of `0.995` and `1`. At 390px, restoring the paths to `.lines` on the same demo page changed 652 plot pixels on the halloumi page at Shufersal Express, 512 at Rami Levy, and 572 on the rum page at Rami Levy; repeat and restored-split captures had zero differences. The dot and text are in a third coordinate space, so the split can also change the alignment with those marks, the usual-price line and the date line. Match the actual viewports or keep the paths in the same SVG; compare with the **original** still chart as well as comparing moving and still versions of rewritten markup.
- **S02. Above-the-fold charts can start empty or blink** (Trace, line 39; `site/motion.js:26–52`). The demo skips a visible chart only if a paint timing entry already exists. Before first paint, even a chart already in the viewport gets armed; late delivery of paint entries is not a visibility guarantee either. The demo uses render blocking, but phase one does not. Test tall desktop, initial fragment, saved scroll position, delayed script and the script running before and after the first paint. Start in the still state whenever the chart is in view; avoid making the first complete view depend on an observer callback.
- **S03. “Six tenths or one second” is not a bound on seeing the answer** (Trace, lines 22–23, 39; `site/motion.js:31–52`; `site/motion.css:34–40`). The code accepts `0.58` on a callback, but observes thresholds `0` and `0.6`, so not every passage through `0.58` generates a callback. A grazing scroll can start and cancel the timer repeatedly, showing the bare grid on every pass; a sliver that stays can wait one second before a further 1.4 seconds to finish. A large scroll jump can miss the chart altogether between observer samples. Specify partial exposure, edge contact (`isIntersecting` can be true with zero painted area), a fast pass, exit during animation, and fail-open cleanup. Consider completing unseen traces without animating or skipping entrance motion when the chart is approached fast.
- **S04. Back, restored tabs and hidden charts lack a Trace lifecycle** (Trace; `site/motion.js:28–52`; `search.js:413–441`). A browser can keep the live page in its back-forward cache, including `.arm`/`.go`, observer and timers. An offscreen armed chart may return onscreen because scroll or viewport changed, and an in-flight animation may resume, finish or have captured a partial frame. Eight of nine charts on the sampled halloumi page start hidden; selecting another store type can reveal another zero-size chart that was armed at startup. Define which states are settled on `pagehide` and restored `pageshow`, whether a newly shown store chart animates, and what happens when the page is backgrounded or the preference changes. Disconnect observers and clear timers when no longer needed; test zero through nine charts, independent reveal and resize/orientation.
- **S05. Print and the script-blocked page need separate contracts** (Trace lines 39–40, replacement for `site-look.md:188`). Screen-only hiding should make Trace itself print still; the demo isn't proof: switching its mid-trace page to print left `animation-name:trace` and today's text at opacity zero. Read's outside-media label and marker need explicit print cleanup, including while focused or while a touch reading is held. With JS blocked, CSS-only Press can still animate and CSS-only Carry can still opt into a root crossfade; Read does not exist. Distinguish “whole, readable document” from “no movement”; test each mechanism, not the demo's still toggle.
- **S06. Trace does not always go from a price on day one to a price today** (Trace, lines 10, 29, 35–38; `chart.py:186–200,220–236,275–282`). The first tracked day can lack a price. The line can be dotted only across a short internal hole, jump a long one, and end well before today. An unread sale today has a tick and the word “today”, not a dot or a price. A sale can also have the usual height or already be running, not be a drop on today's boundary (`site-look.md:538`). The proposed rules hide or fade *all* of `.now`, including the only “today” date when no price exists, and delay the known end price despite “readable from the first frame.” Say what moves for each state; keep dates and today's factual endpoint visible, and do not imply a line or price where none exists. Include flat, leading/trailing, 7/8-day gap, ordinary/green dotted, unread-tick and no-chart cases.
- **S07. Clipping and dash behaviour have no still-mode fallback proof** (Trace, lines 36–41; `site-look.md:549`). The demo moves unread ticks as well as the four price paths (`_make/make.py:25`); the grid, usual-price dashes and axis stay put. Specify that split, path paint order, overlay/date-line stacking, coordinate alignment at fractional widths and the intended behaviour of stroke edges and dashes when clipping starts or ends. `overflow:clip visible` is a functional requirement: if rejected, the armed line need not be concealed and can paint outside its chart. Test feature failure, different pixel densities and `non-scaling-stroke` in Safari/Firefox as well as Chromium. The split avoids animating dashes; it does not prove that browsers paint them identically.
- **S08. No sideways scrollbar is not the same as a fully visible slap** (Press, lines 46, 49). At the first frame in Chrome, with the site font loaded, DEAL/NO DEAL's left edges were −5.1/−7.4px at both 320 and 390px. At 1,280px their bounds were 57.1–432.4 and 542.1–1,111.3px. At those sampled widths the document's scroll width equalled the viewport even after overriding the body clip; leftward overflow can be unreachable, so a zero-width-difference assertion misses the fault. The animation uses `backwards`: yellow is already enlarged and tilted from frame one, then holds for 220ms; it does not first arrive 220ms later. Check text, borders, collisions with “OR” and “?”, delayed and in-between frames, the remembered-store shortcut, fallback fonts, font swap, zoom/reflow and widths near the 48rem breakpoint. Fit the move inside its box.
- **S09. Body clipping masks unrelated overflow** (Press, line 49). CSS `clip` on an ordinary box does not itself make that box a scroll container, unlike `hidden`. On this site the root has visible overflow; [CSS Overflow §3.3](https://www.w3.org/TR/css-overflow-3/#overflow-propagation) applies the body's overflow to the viewport in that case, where `clip` is interpreted as `hidden`. Do not infer either that sticky will break or that every wide element stays usable. A shared body rule can cut off focus outlines, zoomed content and wide elements; the basket's sticky first column has its own `.table` scroller (`look.css:39,256`), so exercise it rather than assuming it is affected. Prefer a fitting transform, or a scoped hero solution with room for the sticker and focus. Never swap in body `overflow-x:hidden` as an untested compatibility fix.
- **S10. The Press selectors do not describe the selected targets** (Press, lines 44–49; demo `motion.css:49–60`; `ship/look-additions.css:46–52`). The mixed cut's `h1 .yes` also matches the green word on *store* pages (`site-look.md:195`). The product selector scales the entire `.tag`, including the plain price panel and barcode, not just its coloured part. Decide whether the moving object is the whole ticket or only the verdict; pin front-only strong targets, quiet Deal/No Deal on product pages, untouched plain labels and badges, and no movement inside the scanner. Verify address-bar/direct-load versus tab restore and the moment another store type becomes visible; stylesheet-only does not by itself mean once per visit.
- **S11. Carry opts in every route and animates more than the claimed object** (Carry, lines 51–56; `ship/look-additions.css:57–65`). Shared `navigation:auto` opts both pages in on eligible same-origin navigation, including links to the method, basket and record pages, not only store-to-product. The proposed pseudo-element rules only adjust durations: default root snapshots crossfade, the header can crossfade/change position as its store line changes, and the browser generates snapshot geometry animations (including group width/height). “The header holds still”, “nothing fades in” and “only transform and opacity change” are not warranted as blanket rules. Scope the route pair, explicitly keep the stable header still, and define the exception for browser-generated motion or remove it. Direct, reload, fragment, scanner, browse, search, new tab and other-origin paths need ordinary navigation fallback.
- **S12. Carry needs one *correct* named pair, not just two names** (Carry; `site/motion.js:60–81`). The demo assigns at most one source name and one badge per click and names one visible `.tag` at boot, so there is no inherent duplicate in that happy path. But a destination can have no matching verdict, a different store type, or a newly revealed section. A search result is a name and barcode, no `.badge` (`search.js:317–323`); a `store/…` source URL alone does not show the badge travelled. The click handler also doesn't check modifiers, target, `defaultPrevented`, or an actual snapshot, so cancelled/new-tab clicks can leave stale names. Use a single eligible source and destination matched by barcode and store type at capture time; clear names after capture/skip and suppress Press only for the label actually carried. [Duplicate rendered transition names abort the effect](https://developer.mozilla.org/en-US/docs/Web/CSS/view-transition-name).
- **S13. Back and Forward need a separate design, not just a reverse promise** (picks table and Carry). In the Chrome demo, a real click from the Rami Levy list to `7290005020353` produced a ready transition; Back restored the store page with `pageshow.persisted=true`, scroll position and the named row still present. That is exactly the state the click handler relies on. On a cache miss the store document is rebuilt and has no click-derived row name; it can also have changed results, filters or a removed/offscreen row. Specify how to re-identify the row on a valid restore, or deliberately skip the carry on a miss. Test cold and cached Back/Forward, restored scroll and focus, removed/reordered rows, and a user who switched store type while on the product page. If matching requires new session storage, the “none added” decision must be revisited.
- **S14. Render blocking has a broader cost than Carry's audience** (Carry, line 55; `shell.py:52,80`; `search.js:572–603`). In engines that honour it, a head script with `blocking="render"` delays paint until it executes: cold fetch, defer scheduling, parse and all its startup work, including unrelated changes to search, the store layout and the scanner button. `defer` is not a cure once rendering is explicitly blocked. An older Chromium can honour it without supporting cross-document transitions; reduced-motion users and direct loads get the cost with no Carry. [Chrome's instructions](https://developer.chrome.com/docs/web-platform/view-transitions/cross-document#render-blocking) explain the early listener requirement, not a requirement to block this whole script everywhere. Separate the first-paint problem from the transition problem and measure both before changing a shared tag.
- **S15. Browser support is a qualified fallback, not a tested result** (Carry, lines 53–55; “Constraints”). [MDN's `@view-transition` data](https://developer.mozilla.org/en-US/docs/Web/CSS/@view-transition) lists Chromium/Edge 126, Safari/iOS 18.2 and Firefox preview, not general Firefox support. [`pagereveal`](https://developer.mozilla.org/en-US/docs/Web/API/Window/pagereveal_event), the Navigation API and [`blocking`](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/script#blocking) need separate compatibility checks; the at-rule, an event, and a successful named pair are not interchangeable. Add these sources to the design, distinguish Chrome's demo from the shipped rule nested in the motion media query, and test that an unsupported or skipped transition never delays, intercepts or changes a link's destination. CSS parse support only is not proof of working navigation.
- **S16. Define Read's source of truth jointly with the chart** (Read, lines 59–60; `chart.py:186–201,220–236`; `verdict.py:165–168,206–237`). Encode the calendar days from the first tracked day through today inclusive, from the same Python day prices and flags that feed the chart. Historical priced day = the lower price under S1, with the chart's sale flag even where the price did not fall. Missing or untracked day is missing even when a dotted bridge paints at yesterday's price; an unread sale is a distinct state. Today takes `found.today_price`, `found.counting`, or the `price_unread` tick, not an extrapolation or another historical calculation. Account for rounding, multi-buy/club/per-kilo prices, today without a price, short history and a span crossing a month or year. The demo infers prices from rounded path heights and picks a nearby stated figure (`_make/make.py:49–80`); even a stated figure can be the wrong one for that day. Its successful examples are not correctness fixtures.
- **S17. The codec and overlay can disagree with the actual chart** (Read, `site/motion.js:84–109,145–159,199–202`). Runs are expanded without checking count, date, accepted token, total span or the maximum; malformed or partial data can leave an empty range, produce `NaN` or create an enormous loop, with no fallback defined. Reject just that enhancement without impairing the still chart or other charts. Define cents/display precision and canonical tokens; match the SVG's actual x/y coordinates, rather than recalculating independently from formatted axis text, a hardcoded 200 and a separate half-rounding implementation. Tap the first and last day, midnight-date boundaries, step edges, and each gap kind at narrow and fractional widths.
- **S18. Touch competes with vertical scrolling and zoom** (Read, lines 62–63; `site/motion.css:75`; `site/motion.js:204–217`). `touch-action:pan-y` leaves vertical pan to the browser but does not permit pinch zoom over the plot in engines honouring it ([MDN](https://developer.mozilla.org/en-US/docs/Web/CSS/touch-action)); test or permit `pinch-zoom`. The demo claims a pointer and paints on down, before it knows whether the shopper is scrolling. `pointercancel` hides the read but there is no `lostpointercapture` handling or active-pointer guard; a second finger, diagonal swipe or release off the plot can leave misleading output. Make tap commit on release, let vertical and pinch gestures win, and offer a practical single-tap/no-drag date picker as well as fine adjustment (at 320px, 91 days divide a 178px plot into roughly 2px slots). Check scroll starts on the chart, pointer cancellation and [WCAG 2.5.2](https://www.w3.org/WAI/WCAG22/Understanding/pointer-cancellation.html), 2.5.7 and 2.5.8 on real hardware.
- **S19. A transparent slider is not a discoverable keyboard or screen-reader control** (Read, line 61; `site/motion.js:125–141,213–219`; `site/motion.css:83–84`). The native range plus `aria-valuetext` is a useful starting point, not proof it will be announced. In Chrome an Arrow-style `input` event can display the figure; that does not verify physical key navigation or VoiceOver, TalkBack or NVDA speech. The range is invisible, pointer-inert, only indicated by a parent `:has()` focus rule, and multiple store types give it the same spoken name. Provide a visible label/control and focus indicator (including without `:has()`), identify the store type, test Tab order, Home/End, arrows, Escape and blur, and give touch screen-reader users an alternative to slider gestures. [WAI's slider pattern](https://www.w3.org/WAI/ARIA/apg/patterns/slider/) specifically cautions about touch assistive technology. Make the date, currency, price status and conditions intelligible without relying on eye, colour or double announcements.
- **S20. The riding label is not a durable or always readable answer** (Read, lines 62, 66; `site/motion.css:77–84`; `site/motion.js:161–170,211–219`). It disappears on a mouse leaving the plot, cannot itself be hovered (`pointer-events:none`), and has no Escape dismissal. It can cover adjacent content or move above the viewport; it is `nowrap` even if wider than the plot; the 2.5s tap timeout is arbitrary and untested. If keeping hover, account for [WCAG 1.4.13](https://www.w3.org/WAI/WCAG22/Understanding/content-on-hover-or-focus.html), including hoverability and dismissal when obscuring anything. Better: a stable readout that a deliberate selection leaves visible, with a way to clear it. Test big text, forced colours, contrast against strokes and grid (ink on paper alone does not cover a spot over the line), top/bottom edges, and cramped phone layouts. The picked noticeable mode must not replace today's endpoint, as the quiet demo does.
- **S21. Read's cost is per input and per chart as well as per file** (Read and “Bytes”; `site/motion.js:111–176,199–223`). On the nine-chart demo eight ranges were created although only one chart was visible. Each pointer move reads geometry, rewrites text and ARIA, creates DOM nodes and reads `offsetWidth` after writing, even for the same day. That can force style/layout on the input path; no “cheap keyframe” rule prevents it. Reuse nodes, update only on a changed day, cache geometry until layout changes, and avoid constructing controls for hidden sections before needed. The CSS cursor also promises interactivity if `data-days` exists but JavaScript is blocked, fails or rejects the data; enable the affordance only after setup succeeds.
- **S22. The draft words need a shopper read, not only a technical match** (lines 68–75; `store-first.md:21,90–110`). “Price on a day” is awkward and omits the store; “on sale, price not read” is the existing key but not a natural spoken answer and can sound like a reader fault. “No price that day” can imply the item had no price anywhere. Try “Check a past price at Rami Levy”, “No price recorded for 17 November”, and “On sale; the price wasn't available”, with short dates visually and full explicit dates/currency spoken as needed. Keep “per kilo” or applicable conditions where supported; never present file prices as what a shopper definitely paid or assume historical fine print is known. Pin all exact wording, including today's vs past-day forms and missing/unread states, after review on the built page.
- **S23. Reduced motion should retain access, not necessarily a chasing label** (Read and constraints, lines 63, 79–84, 89). Read is useful and not an autonomous animation, but a tooltip that tracks a finger continuously and moves between days is still moving content. Keep the ability to read dates, with a stable location and deliberate changes especially under reduce motion; no 2.5s timer for keyboard or assistive reading. Test the actual OS/browser preference, first load and runtime change, plus print and blocked scripts. The demo's “Reduce motion” is a manual class switch and `site/demo.js:130–135` expressly says the demo can move even while the OS asks it not to. Scope the startup match and cleanup to the same media as the CSS; Carry's CSS and JavaScript side effects both need gating.
- **S24. The Bytes table uses the old headline and source bytes, not the published cap basis** (lines 49, 93, 97–107). `ship/measure.py:19–34` includes Read but selects `stick: recommended`, the old 414-byte mix with 2.5°/2° and 8% scale, not the owner's 5°/4° and 16%. The main source is 21,936 bytes (5,524 with gzip level 6); after font hashes it is 21,980, hence 20 bytes short of 22,000. Replacing the old mix with the quiet product rule plus the stronger demo headline and a front-scoped clip (458 bytes), and assembling the same sections into the intended media rule, gives **23,455 / 23,499** (source / published) in step 1, **24,446 / 24,490** with Read, and **24,926 / 24,970** with Carry. The last published sample is **6,278 gzip bytes**, **530 raw bytes below 25,500**. So the picked demo rules fit, including Read, but the corrected CSS, accessible fallback and regression fixes are not measured; this is not a budget for them. `tests/test_assets.py:159–163` tests the hashed output with strict `<`, not the source file; the final usable headroom under that convention is 529 bytes.
- **S25. Read HTML bytes are averages presented as bounds** (lines 60, 103, 106, 111; `ship/measure.py:45–56`). Measuring the 33 actual attributes across 36 demo charts gives **32–93 bytes**, not 36–59 per chart; the latter are rounded page means among charts with attributes. The largest sampled page at 31,781 bytes has nine charts but only eight attributes (469 bytes in total); adding 1,035 Trace bytes, those 469 bytes and the 18-byte tag delta gives 33,303. That supports the sample, not the real maximum. A 91-day history with a different value every day can take hundreds of bytes *per chart*, before any readable fallback. `tests/test_golden_90.py:637–645` caps a synthetic fixture; the live check uses `MAX_PAGE=60_000` (`product.py:111`, `check.py:345–347`). Measure the maximum and distribution in a full representative build with nine long, noisy histories and use the 45,000-byte design limit there too; don't infer it from the golden test.
- **S26. “Storage only” and the cent claims need corrected assumptions** (“Monthly cost”, line 111). The 3 December run logged 25,810 uploaded pages (all kinds), not a standing upper bound on product count. At that count the stated worst-case Trace arithmetic is 26.713 MB/day and 0.8014 decimal GB for 30 old versions: at the quoted $0.025/GB-month, **about $0.02**, not safely under it (and add the current generation or use the billed unit explicitly). Read at even the old 59-byte assumption is 13.7 MB/day, about $0.0103 for 30 old versions; at 93 bytes it is about $0.0167 for 30 old plus current, still not a production bound. `site-look.md:481` labels the regional rate unverified; `site-template.yaml:28–42` supports the 30-day noncurrent rule. Storage, transfer, compute and build time differ: S3 stores the HTML bytes, CloudFront can compress transfers, and Lambda still has to encode, render, check and upload the new bytes daily. Price storage and transfer with stated unit/rate/traffic assumptions, confirm the regional rate or mark it unverified, and measure time/memory and on-wire Brotli before claiming other costs are negligible. No new request is not no new cost.
- **S27. The proposed test and mutation lists do not close the new rules** (lines 115–125). The four proposed mutants cover the outer media rule, a keyframe property, a duration mismatch and unarmed opacity. Add or explicitly retarget the following independent checks and planted bugs; a hash change is not a semantic test:
  - **Shared/CSS:** motion escaping into print/reduced mode including native Carry; transition and infinite/repeat bans (retain the existing `:3516` transition mutant); total delay + duration over the limit; cut delay and easing mismatches independently; hidden data via fill or selectors; the larger published CSS cap and the real build HTML cap; any new request or storage write if keeping those promises. Keep the existing no-`@import`/outside-URL checks in `tests/test_look.py:329–335`; validate nested media/keyframes, longhands and comma-separated shorthand entries without weakening them.
  - **Trace:** wrong/missing path, wrong paint order, mismatched `viewBox`, viewport or aspect ratio, scaling text, duplicate spoken chart, wrong `aria-hidden`, misplaced ticks; then wrong threshold, early/late or uncancelled linger, initially visible arming, unavailable observer/clip, replay, stale restore/print, and revealing one chart affecting another. Tests for the four observer behaviours are proposed, but their mutants are not. Pixel and accessibility checks complement, rather than replace, deterministic fixtures.
  - **Press:** wrong target, timing, easing, tilt, scale/order for the picked headline, quiet product cases versus a plain label or store headline, clipped/offscreen frame and a second press after a genuine Carry. Plant local overflow/focus and scanner-motion regressions, not only a generic missing media rule.
  - **Read:** independently break day/date offsets, run counts, bounds/validation, old/day versus today's price, sale flag, each missing-state mapping and bridge handling; remove the no-JS equivalent or let the control exist when disabled; mis-map touch, pinch/scroll or cancel, disappear on keyboard focus, lose the name or `aria-valuetext`, omit dismissal, hide or move today's figure, show in print or disable access under reduce motion. Test the new shopper words, print and contrast/focus states. The draft lists no component-level Read tests or mutants.
  - **Carry:** wrong tag form/route/depth or early/late setup, duplicate or wrong name, stale/cancelled click, badge absent/wrong store, failed or unsupported transition, wrong Press suppression, Back with and without cached DOM, changed list, ordinary links and reduced motion. Assert no new same-origin/asset permissions by accident. Keep the scanner's still tests and exercise both scripts together; existing scanner collision mutants at `:4806–4810` are examples, not coverage of any new identifiers.
- **S28. Release criteria are missing for the stated grade** (“Build order”, constraints and “Checked”). Three deploys do not replace evidence before the first public deploy. A paused frame proves neither smoothness nor comprehension. Use a private HTTPS preview reachable on phones (the Mac's LAN is not reachable from the owner's phone); compare still vs candidate on cold/warm loads, slow network, scroll and navigation. Measure first paint and largest contentful paint, layout shift from fonts and script-arranged content, interaction delay on search/scan/read, dropped frames and long tasks; state a baseline and acceptable regressions before measuring. Check a real iPhone and Android, Safari and Firefox, both themes, keyboard and screen-reader paths, print, no script and slow/error paths. Run a representative daily build with the usual growth/headroom checks. A fresh review, the owner's read and a next-morning check complete the release; none is a substitute for the pre-deploy phone read.
- **S29. The governing docs do not yet agree on the picked feature** (“What changes in `docs/site-look.md`”, “Rules argued against”, “The owner's picks”). The replacement for line 188 states “nothing answers hover” and a wholly still script-blocked page, yet the chosen Read demo answers mouse hover and Press is CSS-only. It doesn't describe Read, the quiet/strong split or when Carry may suppress Press. Line 70 separately prohibits changing `search.js`, line 66 says one script “unchanged,” and `shopper-site.md` scopes the script to finding pages; simply striking the non-goal at line 71 doesn't reconcile those. `store-first.md:26` is a separate document, not edited by changing `site-look.md`, and its line 39 still stands. Specify exact amendments by increment (including the current appendix and test that pins it), where the sanctioned behaviour stops, and which constraints are preserved. The layout, price rules and scanner's no-motion contract are not silently amended.

### Minor

- **M01. The unpicked strengths still have misleading comparison figures** (picks table, Press). The ordinary noticeable headline runs for .26s per label in `site/motion.css:53–54`, not the product's .24s; quiet Trace's last column starts fading at .5s, before the .6s line finishes. The .16s quiet Press and stronger picked durations/tilts match their CSS. Label the earlier variants as comparison-only and state the actual selected values separately.
- **M02. Carry adds 18 bytes, not 17** (lines 55, 103). `blocking="render"` is 17 without the mandatory separating space. At 25,810 pages the delta is 464,580 raw bytes each morning if applied everywhere. Distinguish all-page tag overhead from per-chart markup.
- **M03. Script totals are estimates without a reproducible shipped measurement** (lines 42, 54, 64, 102, 129). `measure.py:35–44` does reproduce 1,650/1,600/6,102-byte excerpts and 28,111/9,495-byte baseline raw/gzip. The excerpts omit shared constants, wrapper and setup, and include demo hooks and unpicked Read code. They don't reproduce the combined 37,500 or “2,840 more gzipped”; naively joining the baseline to the demo without replay, but retaining its class gates, gives 39,304 raw and +3,424 gzip, not a production estimate. Emit and measure one complete production-shaped file per phase, with the actual wire encoding also reported.
- **M04. The sample Trace markup figure is valid but limited** (lines 42, 103, 140). `measure.py:45–56` reproduces +115 on each of 36 sampled charts, subtracting demo head and Read attributes. The alternative's “about 18” has no measured sample or equivalent accessible/clipping markup in that script. Mark it unverified until measured on identical fixtures, including compression and any unique clip IDs or wrappers.
- **M05. Chart and CSS constants are easy to put out of sync** (“What changes”, tests; `chart.py:89–112`, demo CSS, `site/motion.js:157`). The 200/224/64 dimensions and the chart word placement are real current values. Specify what derives from the existing geometry and what is deliberately pinned by a cross-layer test, including the 1px border. Matching `viewBox` strings alone is insufficient.
- **M06. The phase-one cap is a different decision from the final cap** (lines 93, 105, 129–132). “24,000 for the first step” is a plausible interim budget, not the owner's stated 25,500 decision. Say whether the test is raised once or per phase, on published bytes, and replace the old appendix byte line with the measured result (`tests/test_look_appendix.py:28` pins the appendix itself).
- **M07. The demo picker does not faithfully replay the owner's combined pick** (index lines 41 and 65–67; `site/demo.js:13–46`). The linked headline is the older noticeable one unless `head=x` is used (or cached demo state happens to retain it), and the combined “Recommended” set defaults to `head-l`. A “first visit” or “Back” trial can also inherit a store selection from a prior trial. Record exact URLs, preferences, storage state and which link was used when gathering evidence.
- **M08. “Only transform and opacity” is not a performance result** (constraints, line 81). Custom Trace and Press keyframes use those properties, but paired transforms with clips, SVG text and multiple snapshots can still paint or allocate layers. The cited 64×224 column matches today's CSS; the “repaint for .2s” is already labelled unverified and needs a trace, including simultaneous effects. Include browser-generated Carry separately. “No dependencies” is true of the proposed runtime libraries; the observer, clip, navigation and browser-test requirements still need documenting.
- **M09. The shared-script working note needs acceptance checks** (line 125; `search.js:84–88`, `scan.js:130–136`). The escape hazard and shared classic-script scope are real, and the demo's closure is useful. Say to preserve the `NORMALIZE` block byte-for-byte, check the script's ASCII convention and run the changed mutation groups/staleness check. Update the exact assets and golden pins with a reason; don't repin away unrelated failures. No changes to the scanner's own dialog CSS are called for (`barcode-scanner.md:28–30`).

### Nit

- **T01. The “hairline” is not literally the wrapper's border** (Trace, line 38). It is an animated `::after` over the right edge; name it that way so a reader can find it and understand why it disappears.
- **T02. “The month” is unstable wording** (Trace, line 35). The site can show up to 90 prior calendar days and can show much less; use “the price history.”
- **T03. “Decided: changed” reads as shipped** (line 139). “Approved if Carry ships” preserves the decision and the document's own “Nothing is built” status.
- **T04. Distinguish the label from the site name and use searchable references.** “No Deal” is the name's styling; “No deal” is the verdict. Link the chart, bytes and motion sections by heading as well as giving current line references, since the amendment itself will move the lines.

### Direction findings

- **D1. Motion at all — measure first.** The strongest case against it is the live page: the heavy type, real barcode and restrained chart already give it a point of view, and someone arriving from a CV may see a performance or taste defect before seeing a benefit. Give a few people unfamiliar with the project five seconds on a randomly assigned still or moving first visit, on a phone and laptop. Ask what it does, what they remember and where to go to check a product; then watch a timed shopping task. Keep still as the baseline. Add motion only where it improves comprehension or recall without costing task speed or polish.
- **D2. “Moves like paper” as the signature — change.** A graph being drawn is legible; a handheld sticker doesn't explain ghosting whole pages, and dragging a price lookup is interaction, not a paper animation. Four effects ask a hiring reader to notice technique on several different pages. Compare the same journeys with no movement, one line-drawing moment, and a still, data-led feature such as N1. Ask which detail someone can describe unprompted the next day. Keep “shelf label” as the design language; let the site's evidence be the signature, with at most one supporting movement if it wins.
- **D3. A noticeable 1.2s Trace on every chart visit — change.** The slow reveal makes a daily utility feel slower, hides the very evidence the shopper came for, and gives less help on flat or missing-price histories. Watch repeat shoppers switch store types and look up three products in a row, with the full still chart, a roughly half-second accent and the picked 1.2s treatment. Measure how soon they can say whether today is unusually low. Start with a still chart; if a short accent wins, keep today's endpoint and essential marks available immediately and avoid replay on restored or already-seen charts. No need to add persistent tracking to do that.
- **D4. The stronger homepage slap — change.** The first-frame Chrome measurements already show cut-off edges on phones; the live still headline is already the loudest element. Even if the words remain readable, the border running out of the viewport can look like a broken layout. Put still, a gently anchored press and the selected slap in the same real-phone first-look test; include a cold font load at the narrow breakpoint. Drop body clipping and use still by default; only retain a small, locally contained accent if viewers notice the page's message before the move.
- **D5. Read any day now — change.** It is the only picked addition that answers a new question, but “which day was it this low?” is already answered for many visits and the proposed interaction adds accuracy, access and scroll work while search quality and the scanner's phone check are unfinished. Ask shoppers to find a prior price using today's page; count where exact dates matter and compare a native dated receipt with chart scrubbing on one set of products. Protect the search and scanner work. If the need shows up, ship the readable static version first and add an interactive enhancement only if it is faster or clearer.
- **D6. Carry with global render blocking — change.** It taxes direct visits, disabled-motion readers and unrelated pages, while the impressive part only works on selected same-origin paths. Try a static destination, a deliberately eligible store-to-product pair with ordinary navigation fallback, and the global blocker, with cold and warm runs on a slower phone; compare first paint, focus/Back and the user's sense of continuity. Drop the global blocker. If no approach keeps the answer prompt and links ordinary, drop Carry; good navigation and clear store context are more valuable.
- **D7. One shared bundle for everything — change.** It avoids an extra request but makes method, record, basket and browse parse code for charts they never show, and couples visual tweaks to a search script with a large test surface. A separate blocking stylesheet on every page would not help. Compare the small shared CSS needed to preserve the first frame, a product-only load for optional interaction (with the scanner's lazy loading as a precedent), and the all-shared build on real request/parse traces at cold and warm cache. Initially keep small first-frame rules shared; isolate optional Read code and load it only on a product page at deliberate interaction if the measurement warrants it. Keep one initial script per page; if a runtime file or a different page-specific head is chosen, document the asset/checker changes, cache strategy and failure fallback precisely.
- **D8. Opposing transforms vs about 18 bytes of clip markup — measure first.** The pair of viewports already changed the still chart; “transform” doesn't establish compositor-only work. The proposed clip alternative might repaint more on a low-end phone or require more than 18 bytes once correct. If the quoted sizes held, 97 bytes saved per chart is up to 22.53 MB per full morning at the all-nine assumption (roughly two cents/month in retained storage at the draft rate), with a more immediate gain in page-cap headroom. Prototype both against the same single-line and worst-case charts; compare exact still pixels, edges/dashes, raw and compressed bytes, layer/paint time, frames missed and print in Chrome, Safari and Firefox. Prefer the less complex approach that preserves the chart and passes the phone test, or no trace if neither does.
- **D9. Three public deploys after headless frames — change.** Coupling Trace and Press in the first public step hides which one helped or hurt. Read changes the accessible information contract; Carry changes global loading. Use a phone-reachable non-public preview to compare one visual change at a time against still, then verify the exact picked cut with the matrix in S28 and a representative daily build. Release only the first winner, with a rollback limited to that change and a first-morning check; stage Read separately if warranted, and leave Carry off unless it clears its own evidence bar. A real phone and a person watching the motion come before the first public release, not after.

### New ideas

Ranked best first. The byte and effort figures are rough raw additions, not measurements; reuse the current CSS where possible, because the published stylesheet has only 20 bytes before its current ceiling. All can retain the existing one-script static shell, remain readable without new JavaScript, and add no animation or reduced-motion exception. Confirm the page-size cap and shopper wording on the chosen implementation.

- **N1. A deal and a “no deal”, side by side.** On the front page, just below the store picker, two small shelf tickets let a visitor see the site's point without first knowing a barcode: one price really is below what it usually costs; beside it is a promotion that barely differs from usual. Each ticket says where, at what price, and why, with conditions in view and a link to the real product. This makes the existing green/yellow design mean something immediately: the surprising contrast comes from the data, not a slap. Build both in Python from the day's verdicts, reuse the tag type/rules, pick deterministic well-supported examples from the same store type where possible, and show one or neither honestly on a thin day. About 0.7–1.5 KB of front-page HTML, near-zero new CSS if existing classes fit, no JS and roughly 1–2 days with selection, wording and fallback tests. Keep the picker and scan first for aisle shoppers; don't call the yellow example misleading. Replaces the stronger Press as the homepage signature. **If only one idea is allowed, build this one.**
- **N2. A price-change receipt.** Under the chart, “See price changes” opens a quiet receipt: “3 December — ₪13.90”, “19–30 November — ₪19.90”, “18 November — no price recorded.” It gives a date someone can find, copy or print without landing on a two-pixel day; distinct missing entries make the chart's gaps honest. Render adjacent equal states as dated runs in native `<details>`/table markup from chart inputs, with currency/unit and sale status in words; open without a script, keep the same one line. A small subset of recent changes is roughly 0.3–0.9 KB per shown store type; full, jagged history can be several KB *per chart*, so measure and consider a build-generated plain history page for full runs only if needed (extra assets, links and writes). Roughly 1–3 days for a bounded prototype. Do not silently drop most days and advertise “any day”. Replaces Read's invisible slider and moving tooltip; a full receipt could later be its no-script equivalent.
- **N3. “What do I have to buy?”** Beside a price that applies only when buying two, show “2 for ₪40.00 · ₪20.00 each”; beside a minimum-spend sale, state the amount needed in the same view. A single-unit shopper can see at a glance why the sticker price might not apply, like reading the large and small numbers on a real shelf ticket. Render only where an explicit, validated amount and condition support it, using exact bundle arithmetic rather than multiplying a rounded display price; distinguish units from kilograms, club terms and unknown fine print, and never infer a one-unit price. About 60–180 bytes per applicable part, no required JS, roughly 2–3 days with deal-type fixtures and wording, and no change to the chart or verdict. Sits beside a still verdict and delivers more aisle value than Press; the “When you buy 2” condition already exists, so the new part is the precise, prominent total.
- **N4. Same barcode, different shelf.** Under “Elsewhere today”, the same item reads like a row of shelf tickets: store type, today's comparable price when known and any qualifier, with a link to that store's history. A shopper who already visits two stores can compare what the files say without opening each chart. Matching on the same barcode, not a similar name, is the useful detail; muted, aligned figures make it easy to read. Render the amounts from each store type's existing verdict, keep verdict and price distinct, show unknown/not sold plainly, preserve price units and offer conditions, and don't rank on missing or incompatible figures or call a chain cheap. Roughly 50–120 bytes per row (up to about 1 KB per product), little or no CSS, 1–2 days plus a full size check. Sits beside the chart as a more useful way to connect pages than Carry.
- **N5. Today's changes, a short strip at each store.** A shopper who returns to Rami Levy sees a short “New today” or “Price changed since yesterday” list above the full deals, with a handful of exact before/after pairs and links. The list feels fresh because the store's data changed, not because every page animates again. Build from the same store type and barcode on consecutive complete days; don't call a recovered missing reading a price change, or a changed club/quantity offer the same terms. Say “Price dropped since yesterday” only when supported, leave the strip out on a hole, and keep search above it. Approximately 0.7–1.8 KB per store page, reuse type, no JS, 2–4 days depending on how yesterday's comparable terms are available. Sits beside the still design later; it trades repeat Trace for a real reason to come back.
- **N6. A bookmark that remembers the shelf, not just the product.** A shopper sends a link to the Rami Levy verdict for an item; the recipient's phone opens the same store type for that item, even if they usually shop elsewhere. The page still says the morning it represents and updates tomorrow; the link is a bookmark to the shelf, not a frozen proof or a price promise. Use the existing `#c-<store>` anchors and a plain “Link to this store's price” link under the facts. Keep the fragment available without JavaScript; with the one existing script, honour a valid explicit fragment before the remembered pick, without overwriting it, and keep Back, focus and unknown store fragments safe. Roughly 60–120 bytes per section and 0.3–0.8 KB of shared JS if the fragment needs wiring; about 1–2 days with navigation tests. No new persistence, claims or chart series. Replaces Carry's attention to page travel with useful continuity.

### New ideas for the feel (round 2)

Ranked best first. These change how the existing pages feel, not what they tell a shopper. Bytes are rough raw additions per stylesheet or script unless a markup cost is named; effort is an estimate, including focused checks. The current published stylesheet is tight, so favour replacing existing rules and measure the net change. Start at 390px, check narrower widths and zoom, and keep Hebrew names right to left within the English page. Every resting state must work without the flourish; any movement is optional under the phone's reduced-motion setting. Existing facts, links and native controls stay available without enhancement. No sound, fake barcodes or extra price line.

#### F1. The shelf rail

On the front-page picker, each store ticket rests against a short ink rail at its bottom. Press a ticket and it seats against that rail; the words stay put. The rail is there at rest, so even a quick tap has a firm end without making the shopper wait.

**Why it isn't generic:** A template lifts a card or washes it in a hover colour. Here the edge is the object that takes the pressure, as if the ticket snaps into a shelf strip. The same edge can be recognised on “Your store” when it is already present.

- **Quiet:** The thin lower edge becomes solid while the link is pressed.
- **Bold:** A 2px lip closes against the fixed rail on press; only the lip moves, never the ticket, text or focus ring.
- **Build and cost:** Restyle `#pick a` and `.yours a`; use an inset decorative edge and native `:active`, with a separate visible `:focus-visible`. Roughly 180–400 CSS bytes, no script or markup, half to one day. Preserve tap area and normal navigation; test an interrupted touch scroll, keyboard activation, and forced colours. Never rely on the tap state being visible long enough to confirm a choice.
- **Place:** Replace Carry for store choice rather than animate between pages. It sits beside product Press because a deliberate selection and a verdict on arrival are different moments.

#### F2. Search that sets type

On the store page, matches sit beneath the search controls like lines set on one narrow strip. The product names and the existing barcode digits have separate, steady positions, so a change in results feels like changing what's printed on the strip, not rebuilding the page around the shopper's fingers.

**Why it isn't generic:** A template drops a floating menu or a stack of interchangeable rounded results under the input. This is a fixed piece of typography: ruled rows, breathing room for Hebrew and digits that line up when space allows. No rows fly in.

- **Quiet:** Name above digits on phones, with one continuous edge lining up the box and results.
- **Bold:** Keep that spine and add a single printing mark at the start of the strip; on wider screens the digits sit on their own tabular baseline at the other edge.
- **Build and cost:** Reuse `#results` and its existing linked names and `<small>` digits; CSS only, about 220–520 bytes before replacing old row rules, one day. Keep each result link easy to tap, leave the Scan button in place and preserve the reading order. Try long mixed Hebrew/Latin names, a shorter second query, font swap and the existing announcements. Don't reserve a tall empty panel or change the search ranking.
- **Place:** Sits beside the four moments. It makes the route into products feel designed without claiming that the search result has a badge to Carry.

#### F3. The back of the ticket

On product and store pages, the existing “How this is worked out” and “How a deal passes” fold-outs have one crease. Opening one leaves its heading in place and shows the words underneath as the reverse side of the same ticket. Nothing flips over the verdict or pushes the shopper into a new pane.

**Why it isn't generic:** A template adds a chevron to another white box. Here the top seam belongs to both sides, and the open state changes how the paper is joined instead of introducing a second card.

- **Quiet:** The closed seam is broken like a perforation; when open, a continuous rule joins the heading and the explanation.
- **Bold:** An inset corner straightens into that rule in about 120ms while the full text appears immediately; when still, the two states remain clearly different.
- **Build and cost:** Native `details[open]` and `summary`, with a scoped rule and a decorative corner on a pseudo-element. About 150–380 CSS bytes, no JS, half to one day. Keep the disclosure marker or an equally clear visible replacement, keep the focus outline, and don't animate height or hide text during opening or printing. Test long terms and keyboard opening at phone width.
- **Place:** Sits beside the four moments. It gives the same shelf-label language to a deliberate reveal, where a page entrance effect would add little.

#### F4. A hand-set front page

On the front page, DEAL and NO DEAL look as if someone set them by hand on the same measuring line. On a phone they read as two confident lines, with “OR” and the question mark deliberately placed rather than left wherever the browser wraps them. The finished composition is there from the first paint.

**Why it isn't generic:** A template puts the headline in a centred rectangle and accents one word with a gradient. The interest here is in the relation between the two familiar labels and the small words around them, not in making the hero bigger.

- **Quiet:** Align the two labels' left edges and tune the space around “OR” at the narrow breakpoint.
- **Bold:** Give “OR” and the question mark their own deliberate positions at the edges of the two lines; keep each in the normal reading order and inside the gutters.
- **Build and cost:** Use the existing heading spans, with small wrappers around the plain pieces only if necessary; approximately 200–450 CSS bytes and 0–65 bytes on the front page, one to two days of optical tuning. Keep one natural `h1`, no clip on the body, enough space for fallback fonts and a simple wrap at zoom. No pictures of text.
- **Place:** Replace the stronger headline Press. A composition stays distinctive on a first visit, a return visit and with motion off; quiet product Press can still be judged separately.

#### F5. The chart as a price card

As the chart comes into view on a product page, the whole line is already inked. The edge by today's figure reads like the outer edge of the price ticket above it, so the eye can go straight to the end or follow the history at its own pace. The axis and dates still have room to breathe.

**Why it isn't generic:** A template puts a chart inside a rounded dashboard card or draws it after a scroll. This feels like a small ruled insert from the same shelf system, with one useful edge and no chart chrome.

- **Quiet:** Reuse the shelf rail as a short rule *outside* the chart, aligned with the today column.
- **Bold:** Make the same rule turn one corner around the outside of that column, like an inked corner of a price ticket; never add a mark inside the plot.
- **Build and cost:** Target `.history` and the existing today column with a decorative pseudo-element, or one hidden-from-assistive-technology span if needed. Roughly 120–300 CSS bytes and 0–40 bytes per chart, half to one day. Do not touch SVG dimensions, the step line, tick and gap meanings, or the end label. Check both present and missing prices today; the frame must not look like a second series, a date tick or a control.
- **Place:** Replace Trace: give the eye a destination without withholding the price history. Read any day can still be assessed separately; the card itself is not a new chart control.

#### F6. The scanner's quiet lock

In the scanner, four ink corners frame the camera instead of a line sweeping over it. In the bolder version, the corners lock briefly when a barcode is accepted, in whatever time is already available before the product opens. If it isn't accepted, nothing says it was.

**Why it isn't generic:** A template plays a red laser loop and then a green check. These are plain printer's alignment marks, silent and neutral; green still belongs to the verdict.

- **Quiet:** Use static corner marks in place of the dashed rectangle, with no change to the scanner's still-motion rule.
- **Bold:** On confirmed success only, draw a short connecting stroke on the corners in about 100ms, only if it can be seen without delaying navigation. This version would require revisiting the scanner's existing no-motion rule.
- **Build and cost:** Replace the scanner-only `.aim` styling, about 180–450 CSS bytes; the bold version could add about 70–160 JS bytes tied to the existing accepted-result state, not the camera's first candidate read. About one day for the still version or two with device checks for the bold one. Check contrasting inner and outer edges against unpredictable video, VoiceOver status, permission errors, slow lookup and rapid rescan. Do not touch decoding, introduce a wait, or depend on the mark for confirmation.
- **Place:** Sits beside the four moments. The scanner has a much better event to acknowledge than page arrival, but the still design is the default here.

#### F7. A finger index for browse

On browse pages, the letters look like an index cut into the edge of a stack of labels. The current letter shows as a notch joined to the list; the other letters stay where a returning thumb expects them.

**Why it isn't generic:** A template uses a row of pills or makes the alphabet a horizontal swipe strip. This feels like a printed index, and the chosen letter looks structurally connected to the list instead of just having a different fill.

- **Quiet:** Square, tightly spaced letters with a short bracket on the current one and a matching rule above the list.
- **Bold:** Make the current tab look cut into the row with a stepped outline; the wrapped letters still lie on fixed baselines.
- **Build and cost:** Restyle `.letters` and `[aria-current]`, roughly 200–430 CSS bytes before replacing existing rules, no JS, one day. Keep native links and their existing logical order, a clear selected shape in forced colours, generous touch targets, and wrapping instead of sideways scroll. Isolate Hebrew glyphs from surrounding punctuation; don't mirror the whole page.
- **Place:** Sits beside the four moments. The destination shows the selection at rest, so alphabet browsing neither needs nor benefits from Carry.

#### F8. A blank slip, not a blank screen

When search is waiting, finds no match or fails, a small spot on the results strip holds the waiting mark or the existing empty and error words. The difference between waiting and finished is a clean change in that one place, not a page going quiet, a bouncing loader or a message floating away.

**Why it isn't generic:** A template uses skeleton rows, a spinner or a red alert card. One small unfinished edge can signal that the strip is still being set; a finished empty or error state has a firm edge and leaves the words to explain what happened.

- **Quiet:** Use the existing message and a short stationary rule. Show a waiting mark only during an actual pending search, never on a fast success just to play an effect.
- **Bold:** A broken end mark becomes a solid end stop on settlement, once and in place; it never flashes, repeats or looks like a progress percentage.
- **Build and cost:** Style the existing results and status area; if needed, expose pending versus settled on its container from the existing lookup, guarding against an older query finishing late. About 160–380 CSS bytes and 100–280 JS bytes for real pending state, one to two days. Keep the live announcement and status words doing the work, keep focus on the input, don't announce every brief wait, and don't delay or relabel errors as empty results.
- **Place:** Sits beside F2 and the four moments. It makes the same search strip feel coherent when it has no names to print.

#### F9. The night edition

When the phone switches appearance, the site looks like the same ticket printed for a different background, not like every shape has been turned inside out. The edges and type stay in exactly the same places, and the barcode's existing white plate looks like a deliberate small piece of paper laid on the dark surface.

**Why it isn't generic:** A template inverts the cards and adds luminous accents. Here the quiet marks change weight or shade by role, while the actual green/yellow labels and the scanner-readable barcode retain their jobs.

- **Quiet:** Give the dark theme's minor rules and major edges distinct ink weights without changing any geometry.
- **Bold:** Repeat the white plate's exact corner shape in a neutral, inset outline around the verdict's price area; only the real barcode stays on white.
- **Build and cost:** Tune existing tokens and dark-theme rules; about 100–300 CSS bytes net if existing rules can be replaced, no script, half to one day plus contrast checks. Reserve the existing space for every edge so a theme change does not cause a jump; preserve focus and chart contrast, and test that the plate still scans. Follow system appearance without a fade or a new switch.
- **Place:** Sits beside all four; the difference is felt while everything stands still.

#### F10. The method page as a proof sheet

The method page reads like the neat sheet behind the shelf labels. Its existing section links sit on the same straight edge as the headings; following one lands on a small matching corner mark beside that heading. The mark identifies where the reader landed without towing the page through a smooth scroll.

**Why it isn't generic:** A template turns the explanation into cards or parks a sticky sidebar beside it. This is closer to a print proof: a crisp column, an index that belongs to it and a place on the sheet that is easy to find again.

- **Quiet:** Give the current anchor a small side rule, with no added words or section labels.
- **Bold:** Add the matching corner shape to the index and to the destination; the destination still gets no spotlight, background wash or slide.
- **Build and cost:** Use existing IDs and `.toc`, plus `:target`, `scroll-margin` and decorative CSS outside the text flow. About 160–360 CSS bytes, no JS, half to one day. Preserve natural anchor, keyboard and Back behaviour and the printable layout. Keep the mark inside the gutters and distinguish it from focus and a warning.
- **Place:** Sits beside the four moments. It gives the most text-heavy page the same hand without animating it to match.

**The three to build first: F1, F2 and F3 — “Set against a straight edge.”** The shopper touches a ticket and its edge seats; types and the answers are set against the same kind of edge; opens the fine print and that edge becomes a fold. The shared gesture is that the edge responds and the words stay put. Start with all three quiet versions on the same phone journey. The bold versions are alternatives to compare, not layers to add on top.

### New ideas for the feel (round 3): bolder

The test this round: freeze the page on a 390px phone. Is the idea still obvious? If it takes an animation or a caption to explain what is special, it is too small. These ideas take over a page or a whole interaction, not just an edge. They keep the same facts, words and links. Costs are rough raw additions before removing replaced rules; the ideas compete for the same byte budget, rather than all going in. Use the existing fonts, HTML and script, with no framework, images of text or sound. The still versions must hold up on their own, including under reduced motion, and the same readable facts stay in the HTML.

#### B1. The product page is the label

Open a product and the first screen is one oversized shelf label, not a page title followed by a card: the product name sits on the stock, the verdict takes one side, and the price and real barcode anchor the other. The name, price and verdict feel as if they were printed on one object you could pull off the shelf.

**Why it isn't generic:** A template puts the title, verdict and price in separate components. Here one object owns the first screen, and a deep link from a scan still lands on the strongest expression of the site's identity.

- **Quiet:** Join the existing name and verdict visually with one piece of paper and one price column, then break cleanly before the chart.
- **Bold:** Take the decorative stock out to both screen edges, keep the words inset, and let the existing Deal or No deal occupy a full-width band above its price and barcode. There is no entrance effect.
- **Build and cost:** Recompose the existing product header and `.tag` in CSS and the Python templates; keep one real heading and the store type with its verdict. Roughly 0.6–1.3 KB of CSS and up to 100 bytes per affected section, 2–4 days. Do not duplicate the name, price or barcode. Try long mixed Hebrew names, no selected store, every no-price case, zoom and print. The no-script version can keep the name above the full list of store sections, each with a complete ticket.
- **Place:** Replace product Press. The ticket is memorable as soon as it is visible, and the verdict is already in its final place when a shopper lands.

#### B2. The receipt printer

On the store page, typing is like asking a little register to print: the search box sits above a dark, horizontal printer mouth, and matching names come out on one pale strip with their existing barcode digits. Type again and the same strip is re-set in place; it never becomes a floating menu or a pile of cards.

**Why it isn't generic:** A template styles results as suggestions in a box. The search here has a recognisable object, a visible point where results start, and the long rhythm of a real till receipt.

- **Quiet:** Make the printer mouth and cut end from CSS; the results appear immediately as type on one strip.
- **Bold:** On the first real result set after an empty query, a short blank leader nudges out from the mouth once, 8–12px, while the actual list is already on screen. There's no motion on each keystroke.
- **Build and cost:** Shape the existing `#results` and its list with CSS; keep Scan beside the search flow. For the bold version mark the first settled set in the existing lookup and animate only the blank leader. Roughly 0.5–1.1 KB CSS, 0–0.25 KB JS, no per-result markup if current hooks suffice; 1–3 days. Check mixed Hebrew/Latin names, focus, rapid typing and zoom. Don't hide errors, clip names or delay results to complete the effect.
- **Place:** Replace Carry for the search journey. The memorable event is getting an answer, not animating a trip to the next page.

#### B3. The entrance is the aisle sign

The front page opens on an oversized two-part supermarket sign, with the original title on it; below, the store chooser is the first shelf. As a thumb goes down the page, the sign gives way to actual tickets you can pick, rather than to a new section styled like a different website.

**Why it isn't generic:** A template gives you a centred hero, a primary call-to-action and some cards further down. Here the headline and links read as one thing at two scales: the sign that brings you to the shelf and the tickets you take from it.

- **Quiet:** Let the headline's lower edge become the first shelf rule, with no separate hero frame or shadow.
- **Bold:** Build the headline as two tall, offset ink fields across most of the phone's width. Put the first store tickets tight under the second field, with the scan control still in ordinary reading and focus order. The sign never moves.
- **Build and cost:** Use `render_root`, the current heading spans and picker links; add at most a small wrapper, then use grid and normal flow, with decorative surfaces extending beyond the content but not the viewport. Estimate 0.6–1.4 KB CSS, 0–120 HTML bytes on the front page, no JS, 2–3 days. Don't spend a whole viewport on the sign: verify that a shopper can find Pick a store and Scan quickly at 390px, on a short phone, and with zoom. Preserve the verdict colours' meaning and contrast.
- **Place:** Replace the headline slap. The front page gets a bigger identity without making first-time or returning shoppers sit through it.

#### B4. Pull a ticket off the rack

Press a store ticket and a blank paper corner pulls free of its slot, leaving the name steady. Release and the existing link acts normally; if you change your mind and scroll away, the corner goes back. Nothing travels into the destination.

**Why it isn't generic:** A template scales the whole card down. This is a local bit of stagecraft: the shelf stays in place and the shopper appears to break the seal on one actual object.

- **Quiet:** The corner is a die-cut shape at rest and has a distinct pressed silhouette.
- **Bold:** Let a larger unprinted triangular flap peel diagonally just inside the ticket while pressed. Leave the words in place, and let the link open as soon as the shopper releases it.
- **Build and cost:** One pseudo-element and `:active` on the existing links; a stationary shape or no flap under reduced motion and forced colours. Roughly 0.35–0.8 KB CSS, no JS, 1–2 days. A fast tap may reveal only a frame, which is fine; never hold the link open to stage it. Check scroll cancellation and keyboard focus; don't draw through the text or the focus ring.
- **Place:** An alternative to Carry on the picker, not an extra flourish on B3. If the aisle sign is already visually strong, start without the peel.

#### B5. The chart printed across the ticket

Scroll past the verdict and the history looks like a chart printed on the lower half of the same label. The chart's existing today figure is the far-right end of the composition, not a number in a separate widget. The full line, dates and axis are there the moment the sheet comes into view.

**Why it isn't generic:** A template inserts a dashboard chart with its own card, padding and header. This uses the price label and plot as one graphic, with the shop's price typography above and the engineering drawing below.

- **Quiet:** Let one block of paper stock span the label and chart; a clear cut between them keeps the chart readable.
- **Bold:** Extend the decorative stock to the screen edges, hold the text on its existing safe margins, and set the existing today figure in the same heavy tabular type as the ticket figure, as large as fits without wrapping or covering the chart.
- **Build and cost:** Unify the surfaces around `.tag` and `.history`; change the type in the existing today column only where it fits, keeping the SVG scale, coordinates and markup data intact. Roughly 0.4–0.9 KB CSS and 0–80 bytes per section, 1–3 days. Long prices, no price today, gaps, high zoom and dark mode get explicit layouts. Do not create a repeated price, new mark inside the plot, horizontal scroll or second series.
- **Place:** Replace Trace. The reward for scrolling is an unusually composed chart already available, not waiting for it to be drawn. It doesn't commit to or rule out Read any day.

#### B6. A label with a hole for the camera

Open Scan and the whole screen becomes a piece of shelf-label stock with a hole cut out of it. The live camera is the hole; the same printed sheet holds the instructions and Close. It's a different object from the site, but unmistakably made of the same material.

**Why it isn't generic:** A template opens an app-like black camera overlay with a floating crosshair and buttons on the video. Here the paper around the lens does the work, with no laser, fake flash or task-obscuring texture.

- **Quiet:** One clean rectangular cut-out, ink edges, and the instructions and controls firmly outside the picture.
- **Bold:** Cut two opposing notches into the paper around the camera's long edges so it looks like a ticket fed through a slot. Keep them outside the aiming area. Everything is still except the live picture.
- **Build and cost:** Rework `.scan-view` and its frame in the scanner stylesheet, not global CSS. Use opaque neutral surfaces and decorative pseudo-elements outside video; about 0.35–0.85 KB of scanner CSS, no JS or new asset, 1–2 days plus device checks. Preserve the camera crop and aiming area, landmarks, announcements and the position of Close, with enough room in landscape and at zoom. No change to scan timing or the scanner's still-motion rule.
- **Place:** Sits beside the four moments. It makes a real interaction distinctive without borrowing the site's animation budget.

#### B7. One very short receipt

If a search finds nothing or the connection fails, the printer gives you one short slip bearing the existing plain message. It looks intentionally finished, not like a missing piece of the page. A genuinely slow search can have a blank leading edge for a moment, with no pretend progress.

**Why it isn't generic:** A template drops a red card or a stock illustration for an empty state. A short physical slip is recognisable as the same object that delivers a successful search, only this time it has one line to say.

- **Quiet:** Give the existing message the full width of a short slip with a clean cut at the bottom.
- **Bold:** Make the slip deliberately narrow and use strong, sentence-case type with a sharply cut lower edge; a waiting leader stays neutral and still.
- **Build and cost:** On top of B2, add selectors for the current text results and, only if needed, a real pending state guarded against older responses. Roughly 0.2–0.5 KB CSS and 0–0.2 KB JS, 1–2 days. Read the failure exactly as a failure, never as an empty result; keep the existing announcement and don't pull focus or promise that a blank strip is progress.
- **Place:** Sits beside B2 and the picked moments; build it as part of the receipt idea, never as a standalone effect.

#### B8. A Hebrew letter becomes the page

Open a browse page and the existing letter becomes a large printed initial across the top of the list. The product names start underneath it in their usual right-to-left spelling, as though you've opened a drawer of label stock filed under that letter. Picking another letter produces another sheet already set in type.

**Why it isn't generic:** A template makes the active letter a filled tab and treats every list page as the same. This gives each browse page a different silhouette using the writing already on the site.

- **Quiet:** Enlarge the heading's existing letter and set it apart from the other heading words; no second announced letter.
- **Bold:** Set the letter oversized beside the start of the list like an illuminated initial, in its own reserved area, with the current letter link directly above. It never sits behind readable names.
- **Build and cost:** Wrap the letter already present in the generated heading once and use grid or flow; about 0.35–0.75 KB CSS, 25–70 HTML bytes per browse page, no script, 1–2 days. Preserve logical and spoken order, the text and target size of the links, Heebo fallback and long names. On a narrow or zoomed page let the initial go above the list; don't spread surrounding Hebrew punctuation apart.
- **Place:** Sits beside the four moments; the new letter explains where you've arrived without Carry.

#### B9. Dark mode after closing

At night, the dark background falls away and the actual tickets feel like the few things still under the shelf lights. The chart and explanation stay crisp and calm; the barcode stays on its real white plate. Switch the phone's theme and everything is still in the same place.

**Why it isn't generic:** A template swaps its white cards for grey and adds a glow. This changes what feels foregrounded: only the shelf objects feel lit, with none of the generic lights or simulated shadows.

- **Quiet:** In dark mode make the paper stock on tickets distinctly lighter than the surrounding aisle, using neutral surfaces and the existing verdict colours.
- **Bold:** Make the front sign, price ticket and scanner sheet islands of pale stock against near-black surroundings in dark mode. Most content remains dark; keep pale areas limited so the phone does not feel like a flashlight.
- **Build and cost:** Assign theme tokens locally to the actual ticket surfaces, including their ink, focus and link tokens; approximately 0.4–1.0 KB CSS, no JS, 1–3 days plus checks. This is a deliberate departure from today's uniformly dark surfaces, so test contrast, perceived glare, forced colours and barcode readability. Don't move or crossfade on theme switch.
- **Place:** Sits beside the four, or strengthens B1–B3; don't ship it if the night result is louder and less comfortable to scan than the current theme.

#### B10. The back of the carton

Open the fine print on a product or follow the method link and the existing words are set like the back of a package: compact headings, forms or tables held by strong black rules, and one long, plain reading column on a phone. Opening the small version feels like turning the object over; the method page shows the whole sheet.

**Why it isn't generic:** A template makes expandable cards and documentation pages with the same padding and chevrons. This is a second, recognisable type of supermarket print: dense, exact, and visibly made to hold explanations instead of sales.

- **Quiet:** Give open fold-outs and method sections the same print hierarchy, keeping the native disclosure and existing in-page links.
- **Bold:** Set the method page as a single typeset sheet with oversized section rules and a clear header band; on wide screens one reserved index column, not a sticky menu. The product fold-out takes the same shape in miniature.
- **Build and cost:** Style existing `details`, headings, methods links and tables with scoped CSS; about 0.45–1.0 KB CSS, 0–80 bytes of wrappers per changed area, no JS, 1–2 days. Keep ordinary-size body text, reflow at zoom, print order, focus and Back; avoid styling any explanation as a statutory nutrition or certification label.
- **Place:** Sits beside the four. The change is what the open state feels like; the disclosure need not flip or animate.

**The three to build first: B1, B2 and B3 — “From aisle sign to printed ticket.”** Start at the sign, type into the receipt printer, land on a product that *is* a shelf label. Use the bold still composition for the sign and product, and prove the search strip works even with no nudge. If there is time for just one prototype, make B1: a phone deep link from a scan or CV is enough to see the idea, without the visitor having to take the intended tour.
