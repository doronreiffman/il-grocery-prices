# The site's motion: "Moves like paper" (design, q62)

**Grade (the look's, `docs/site-look.md` line 3):** "a portfolio piece for job applications at production quality: professional, elegant and impressive at first glance; accessible (WCAG 2.2 AA in both themes); fast; light and dark; phone and desktop".

**Status:** revised on 4 December 2026. It describes what will be built: every pick the owner made on the demos (four rounds, recorded in "The owner's picks", at the end), with the outside review's checked findings folded in. A finding's id stands in parentheses where it is resolved, and "The review's findings, one line each" lists them all. Step 0 is merged (the frames tool the steps' checks use; nothing to deploy). Step 1 is built (the motion rule and a Deal's or No deal's label slapped on, the owner's pick on the built page, 6 December 2026: "On the built pages") and deployed on 6 December 2026, live with the next morning's site run. Step 2 is built (the front page's DEAL and NO DEAL slapped on, a smaller slap below 22.5rem, their first frames cut at the front page's main box up to 77.49rem) and deployed on 8 December 2026, live with the next morning's site run. Step 3 is built (a product's and a store's fold-outs end in a dashed seam, with a rule down the page's edge and a small corner that turns down into it when one is opened) and deployed on 8 December 2026, live with the next morning's site run. The steps after 3 wait while other work goes first (the owner, 8 December 2026). The owner answered its three questions on 5 December 2026, each as recommended, and accepted the revision's own changes from the demos ("Answered by the owner"). The build plan: `docs/site-motion-plan.md`. The build amends `docs/site-look.md` and three other designs as "What changes in the other designs" says.

**Marks used here.** *Measured*: counted this revision from the demos' rules, from the site's own files, or from real pages. *Estimated*: worked out, not counted. *UNVERIFIED*: not checked at a source this revision.

### The idea

The look already says what the site is made of: a supermarket's printed things. Motion follows the same idea. Things move the way those paper things do, and in no other way.

- A line is **traced**: drawn once, first tracked day to today, in the order the days happened. A **ruler** is then laid on it at today's price.
- A coloured label is **pressed on**, as a sale sticker is stuck on a shelf edge. A plain white label is not a sticker and does not move.
- Paper answers a hand: a store label's corner **peels** under a finger, a fold-out's seam **straightens**, a receipt **comes out** of its printer, a label is **stuck** on a scanned product.
- What a shopper picks up is **carried**: the thing tapped travels to the next page.
- One thing is read by touch: a finger on the chart **reads** any day's price.

What makes a site look generic is the same few moves on everything: blocks fading up on scroll, cards lifting under the pointer, numbers counting up, loaders shimmering. None is here. The rules:

- Nothing fades in from nowhere or floats up.
- Nothing loops, pulses or bounces.
- Each thing moves once each time its page is loaded, or once for each press of a finger (S10: "once" is a page load's, not a visit's).
- Nothing moves on scroll but a chart's one drawing.
- Nothing lasts longer than 1.4 seconds. One exception, the owner's pick: a chart's ruler is down 1.7 s after its chart starts, and its marks are in by 1.85 s.
- The answer (the label and its price) is readable from the first frame. One exception, the owner's pick: the front page's guessing card keeps its answer folded until a guess or a tap.
- Nothing answers hover but a chart's reading (S29).

Every rule that moves anything sits inside one block of the stylesheet, `@media screen and (prefers-reduced-motion:no-preference)`: it applies only on a screen, and only when the visitor has not asked the device for less motion. This design calls it **the motion rule**.

### What is built, at a glance

"Sheet" is the site's one stylesheet (`look.css`), "script" its one script (`search.js`); the scanner has its own two, loaded on a tap (`scan.css`, `scan.js`). "Step" is the build order's.

| Piece | Page | What a shopper sees | Needs | Step |
|---|---|---|---|---|
| Press, a product's slap | a product | a Deal's or No deal's label is slapped on as it appears | sheet | 1 |
| Press, the slap | the front page | DEAL and NO DEAL are slapped on | sheet | 2 |
| F3, the back of the ticket | a product, a store | a fold-out's corner straightens into a rule | sheet | 3 |
| B4, pull a ticket | the front page | a store label's corner peels under a finger | sheet | 4 |
| The dated list | a product | "What it cost each day", a fold-out under each chart | page | 5 |
| Trace, noticeable | a product | the line is drawn behind a hairline, then today's dot and price | sheet, script, page | 6, 7 |
| G1, lay the ruler | a product | a hairline at today's price, a mark under each day this low | sheet, page | 8 |
| Read any day | a product | a finger on the chart reads that day's price | sheet, script, page | 9 |
| G7, the label taken apart | the method page | one real label drawn as five layers, each with its rule | sheet, page | 10 |
| B2, the receipt printer | a store | search results come out on a paper strip | sheet, script | 11 |
| F8, a blank slip | a store | a short stub of paper while a search waits | sheet, script | 12 |
| G6, guess first | the front page | one real promotion, a guess, then its history | sheet, script, page | 13 |
| F6, the quiet lock | the scanner | corner marks that join when the site has the page | the scanner's own | 14 |
| G5, snap and stick | the scanner | the picture holds and the verdict is stuck on it | the scanner's own, script | 15 |
| Carry, noticeable | a store to a product | the name and label tapped travel to the page | sheet, script, page | 16 |

### The four moments

**1. Trace (noticeable).**

- *For a shopper:* the eye is led along the price history and lands on today, where the drop is. The label above already gave the verdict and today's price, so nobody waits for the answer.
- *What is seen:* the line appears from the first tracked day to today in 1.2 s, behind a thin upright hairline. As the hairline arrives, today's dot is pressed on and today's figure is written. All of it is over 1.4 s after it starts.
- *What moves and what stands (S06, S07).* The grid, the ₪ axis, the dates and their marks, the usual-price dashes with their words, and the word "today" stand from the first frame. What the hairline uncovers, in day order: the price line (ink, and green on sale days), its dotted stretches, and the green ticks of sale days whose price was not read.

  | The chart's state | What the trace shows |
  |---|---|
  | A price today | the line, then the dot pressed on and the figure written |
  | No price today (not sold, a sale price not read, too few files) | the line ends at its last day with a price; the hairline still crosses the whole plot at the same pace; nothing is pressed or written; an unread sale's tick under today appears as the hairline reaches it |
  | Days with no price inside the history | the hairline passes them at the same pace: a dotted stretch appears as drawn, a gap stays empty |
  | A flat line | drawn like any other |
  | No chart (no tracked day has a price: `chart.py:188-189`) | nothing |

- *How.* The usual trick, animating a stroke's dashes, was set aside: the line is up to four paths, two already dashed, and `site-look.md:549` lists dashes on strokes that keep their width as still to be checked across browsers. Instead the price paths and the ticks move into a drawing of their own, `svg.pen` (an SVG, the page's line-drawing format, stretched to its box and hidden from screen readers), inside `div.trace`, which lies over the grid and cuts off whatever passes its left and right edges. `div.trace` slides in from the left while `svg.pen` slides the other way by the same amount, so the line stands still and only the cut moves. That is two `transform` animations (a transform moves, turns or scales a box without touching the layout around it) on ordinary boxes; no stroke or dash is touched. The hairline is a 1-pixel box the stylesheet draws on `div.trace`'s right edge (its `::after`), shown only while the cut moves (T01).
- *The split must not change the still chart (S01).* Today the lines' drawing is 200 pixels high with the 1-pixel date line inside that height (`look.css:11`, `:153`), so its 200 units are drawn in 199 pixels. The demo's new drawing took the full 200: the review measured 512 to 652 changed pixels a chart, on three charts at 390 pixels (its measure, not repeated here). The build gives `svg.pen` and `div.trace` the same 199 pixels, and a test pins the pair: the pen's height is the lines' height less its border (M05). Step 6 ships the split with no motion, and is not deployed until headless Chrome shows no differing pixel between the split chart and the chart of the commit before it, on the test pages at 320, 390 and 1,280 pixels in both themes. The demo's own check compared the split with itself.
- *Who starts it (S02).* On the demo the script hid every line before the first frame. It could, because the demo's script tags carried `blocking="render"` (an attribute that makes the browser wait for a script before it paints). The site's tag has no such attribute until the last step, and then on product pages only. So on the site the drawing is the stylesheet's own: each chart's trace is an animation that starts when the chart is first laid out. A chart on screen as the page opens is traced from its first frame, whenever the script arrives, and no line is ever shown and then taken away.
  - The script's part is the charts nobody is looking at yet. When it runs, it puts `arm` (a class that holds a chart's line back) on every chart no part of which is on screen: below the first screen, or in a store type's part that is closed. It takes `arm` off when the chart comes on screen, and taking it off starts the same animation. A chart any part of which is on screen when the script runs is left alone, whatever has been painted.
  - UNVERIFIED: the demo proved these keyframes (an animation's named stages) with the script arming every chart. The stylesheet-first start uses the same keyframes and has not been run in a browser. Proving it on the demo pages is the plan's first task. If it fails, the fallback is the demo's script-armed form with one change: a chart on screen when the script runs is never armed. The trace is then seen on scroll and when a part opens, and on load only where the last step's tag holds the first frame.
  - *How it is tested.* In the script's harness: a chart on screen, partly on screen and off screen; only the last is armed; none is armed with reduce motion on or where the browser cannot report what is on screen. In headless Chrome before the deploy: a product page with the script answered at once, 300 ms late and 3 s late; at 390 by 844, 1,280 by 800 and 1,280 by 1,600 pixels; opened at a store type's anchor; and reloaded at a saved scroll position. Frames are recorded, and for every chart on screen the count of line pixels never falls from one frame to the next.
- *Letting go (S03).* An armed chart is let go at the first of: a third of its height on screen; 0.4 s after any part of it first shows, wherever it is by then. The timer is not stopped by the chart leaving the screen, so a chart that grazes the screen twice does not show a bare grid twice. From the moment any part of a chart shows, its line is whole within 1.6 s and today's figure within 1.8 s (the ruler's marks within 2.25 s). The demo's rule was six tenths of the chart, or a full second: up to 2.4 s. A third and 0.4 s are this revision's numbers, the owner's to tune.
- *A chart's life (S04).* A chart is traced at most once for each load of its page. A chart in a closed store type's part (the script closes all but one: `search.js:441`) is armed, and is traced when a tap opens the part. When the page is left, the script lets every armed chart go and stops watching, so a page the browser brings back whole on Back (its back-forward cache) has no hidden line. A page the browser builds again on Back is a new load: the charts on screen are traced again.
- *Still pages (S05).* With reduce motion on, and in print, none of these rules applies: every chart is whole. With the script blocked every chart is traced once as the page opens, by the stylesheet, and is whole from then on; no fact needs the script (`store-first.md:39`). The script asks the browser's own reduce-motion setting before it arms anything, and listens for it changing (S23).
- *A browser that cannot cut* (`overflow: clip`, the cut used here) shows the whole line while the hairline crosses it: the drawing is lost, nothing is hidden (S07; read from the rules, UNVERIFIED in such a browser).
- *Cost:* 114 or 115 bytes a chart in the page (measured on 94,256 charts); 1,006 bytes of rules (measured on the rules as written here; 1,001 on the demo's); about 1,650 bytes of script as the demo wrote it.
- *Tests and planted bugs:* "Tests and planted bugs", below.

**2. Press.**

- *For a shopper:* the verdict lands like the thing it is. A plain white "No sale today" stays still, so movement itself says "sticker".
- *Product labels, slapped on* (the owner's pick on the built page, 6 December 2026: "On the built pages"). A Deal's or No deal's whole label, its price part and barcode included as on the demo, starts 3° anticlockwise and 10% large and is flat in 0.28 s, easing in, so it holds its tilt and lands at the end, when it is first shown: as its page opens, or as its store type's part is opened. Plain labels, the badges under "Elsewhere today", a store page's rows and the scanner's view do not move (S10). A label that Carry brought is not pressed again.
- *A product page never widens.* A label fills the page's main box, which spans the screen up to 72rem, so the slap's first frame passes the screen's edges (10 to 12.5 pixels a side at 390 on the measured pages). In Chrome 158's phone mode that widened the whole page (from 390 pixels to 400 on the first page measured) and left it so; a cut at the body did not stop it, as the body's overflow passes to the screen. So on a product page, inside the motion rule and up to 75.99rem, the main box cuts what passes its edges (`overflow-x:clip`, which makes no scroll box, so nothing sticky changes; Chrome 90, Safari 16 and Firefox 81 by MDN's compatibility data). Before the script arranges the page, or with it blocked, a label spans the whole main box: without the cut its first frame passed the screen up to 1,210 pixels on the measured pages, and the page widened up to 1,208; past 75.99rem it stays on the screen. Under 72rem the cut is at the screen's edge. From 1,153 to 1,215 pixels the main box's edge is inside the screen, so the cut trims the slap's first frames there: up to 11 pixels of a tilted corner once the script has arranged the page (10.77 measured), up to 29 before it has (29.27), where without the cut the page would widen. At rest nothing on a product page is wider than its main box, so the cut changes nothing at rest (the frames check: every still and finished shot the same).
- *The front page's headline, the stronger slap.* DEAL starts 5° anticlockwise and 16% large and is flat in 0.3 s. NO DEAL starts 4° clockwise and 16% large, holds so for 0.22 s, and is flat 0.3 s after that: 0.52 s in all. Both labels are on the page at full colour from the first frame. NO DEAL is tilted and large from that first frame; it does not arrive later, as the first design's text said (S08: the rule holds an animation's first stage through its delay, the `backwards` setting).
- *Only the front page's headline.* The rule names the headline inside the front page's top block (`pages.py:354`), not every page title: a store page's title also carries the green word's class (`pages.py:382`), and stays still (S10).
- *The first frame stays on the screen (S08, S09).* The demo cut the page's sideways overflow at the body, and the review measured the two labels' left edges 5.1 and 7.4 pixels past the screen's edge at 320 and 390 pixels (its measure, not repeated here). The build cuts nothing at the body: a body-wide cut can hide a focus ring or a wide table. Each label turns and grows from its left edge, into the page, so no first frame passes the screen's left edge. Each label's own box is measured in its first frame, in Chrome, in the site's font and in this Mac's fallback font, Arial Narrow (the page's scroll width cannot see an edge cut off on the left). At 16% NO DEAL's first frame passed a 320-pixel screen (step 0's proof, at 320, 390 and 1,280 pixels), so below 22.5rem both labels start 6% large (1.06, the largest that fits at 320 in both fonts). Measured again at every width from 320 to 1,400 (step 2, 6 December 2026): where the whole headline has just come onto one line, NO DEAL's first frame passes the screen's right edge, in the site's font from 556 to 583 and from 1,037 to 1,085 pixels, in Arial Narrow from 610 to 640 and from 1,137 to 1,232, by up to 55.1. As on a product page, the front page's main box cuts it, up to 77.49rem, inside the motion rule, so on a screen up to that width the page never widens, whatever the font. In the site's font the overhang passes main's edge only where main meets the screen, so the cut trims nothing seen; in Arial Narrow, from 1,153 pixels up, it trims up to 40.1 pixels of NO DEAL's corner for part of its 0.52 s. Since the owner's look in Safari that evening (the "?" alone on its own line), the headline's lines are balanced (`text-wrap:balance`: Chrome 114 on, partly until 130, Safari 17.5 on and Firefox 121 on, by caniuse), and below 326 pixels at the default type size its type shrinks as far as "No Deal?" needs to hold one line with 2 pixels to spare (68.99 pixels at 320 against 70.4). In a browser that balances, those bands are gone: there NO DEAL starts the second line, beside its "?", and measured again at every width from 280 to 1,400, no first frame passes the screen's edge or main's, in either font (NO DEAL nearest, 4.15 pixels from the right edge where the whole headline first fits on one line: 588 in the site's font, 645 in Arial Narrow). The bands and the cut above stand for a browser that does not balance. Not measured: a wider fallback font, which could pass the edge beyond 77.49rem; and a desktop's classic scrollbar, which narrows the page but not the width the rule reads, so that in Arial Narrow NO DEAL's first frame could pass the visible edge at 1,240 to 1,247 pixels by up to 3.6 (worked out). The same scrollbar is counted by the headline's size (`100vw`), so on such a desktop, in a window under about 339 pixels (with a 15-pixel scrollbar; about 341 with 17), the "?" could still sit alone (worked out). The tests pin the declarations that size the headline at rest, under its own selectors: a change there means measuring again. Safari reads the smaller keyframes inside `@media`: at 320 pixels NO DEAL's first frame stayed on the screen (the owner's look in Safari's responsive design mode, 6 December 2026).
- *How:* the stylesheet alone; no script, no markup. So a press plays once for each load of its page, a reload and a page built again on Back included. On a product page the script may run after the first frame until the last step's tag: the labels are then pressed as the page is first painted, and the picked part's press can be over before the script brings that part up the page. Nothing is hidden or repeated either way.
- *Cost:* 450 bytes of rules (431 on the demo's, with its body cut).

**3. Read any day.**

- *For a shopper:* "what did it cost on the 12th?" is the question the chart raises and cannot answer today. Chart heights are whole pixels (`chart.py:210-214`) and the table gives only Lowest, Highest and Today (`chart.py:289-293`), so an exact past price is nowhere on the page.
- **The dated list, for everyone (C1; the owner, 2026-12-04).** Under each chart's table a fold-out (the browser's own, closed until tapped, no script) says "What it cost each day". One row for each stretch of days at one price, newest first:

  > 20 Nov to today: ₪22.90, on sale
  > 10 Nov to 19 Nov: ₪28.90
  > 9 Nov: no price recorded
  > 8 Nov: on sale, price not read

  It lists changes only, a row a stretch and not a row a day, yet every day from the first tracked day to today falls in exactly one row. So every day's price is in the page's own words with the script blocked, and `store-first.md:39` holds. A day the dotted line carries across is a day with no price, and its row says so. A page that would pass 45,000 bytes keeps the latest days that fit, the same days in the list and in Read's data, and the list's last row says "Earlier days: on the chart"; the chart itself still draws every day (the owner, 2026-12-05). The list ships first, as its own step, before the reading.
- **The reading, with the script.** A finger, the pointer or the arrow keys on the chart put a hairline on a day and a spot on the line, and a small label rides above: "17 Nov · ₪19.90 on sale".
- *One source (S16).* `chart.py` writes the list and the script's data from the same list it draws the line from: each tracked day's price and whether a promotion counted that day, then today's price (`chart.py:198-200`), and the sale days with no price read (`:234-236`). Nothing is worked back from the drawing, as the demo did from pixel heights. A day is one of four things: a price; a price on sale; no price; on sale with the price not read.
- *The data.* Each plot carries its days as short runs, `data-days="2026-11-01 9:28.90 24:22.90s"`: the first tracked day, then "days:price", with "s" for on sale, "-" for no price and "u" for a sale price not read.
- *A chart that cannot be read is left alone (S17).* The script checks the runs before it adds anything: their days add up to the chart's own span, every run is one of the four forms, every price has two decimals. If not, that chart gets no reading; its drawing, its list and the page's other charts are untouched. The spot's height is read from the line's own path at that day, never worked out again from the axis words, and the hairline's place from the plot's measured width.
- *Built on first use (S21).* Nothing is added to a chart until a finger, pointer or key first touches it, and never to a chart in a closed part. Its pieces are made once and reused; a move within the same day changes nothing. The crosshair pointer is a class the script sets after it has checked the data, so a chart that cannot be read never looks as if it could.
- *Touch (S18).* Up-and-down scrolling and pinching stay the browser's. A tap reads on release, so a finger that began a scroll reads nothing. A sideways drag reads as it goes. If the browser takes the gesture back, a half-made reading is cleared. With a full 90 days of history a day is about 2 pixels wide at 320 pixels (the plot is 178 pixels there: `chart.py:49-50`), so the arrow keys and the list give the exact day a finger cannot.
- *Keys and screen readers (S19).* Each chart has the browser's own slider, not drawn but reachable by Tab, named with its store type ("Price by day at Rami Levy"). Arrow keys move a day, Home and End go to the ends, and its spoken value is the reading ("29 Nov: ₪19.90, on sale"). On focus the plot wears the look's 3-pixel ring, by a class the script sets, so no browser needs a newer selector for it. A screen reader on a touch screen has the list.
- *The reading stays (S20).* It stays until Escape, a tap or click elsewhere, or focus moving away. The demo cleared it 2.5 s after a tap and when the mouse left; this revision drops both, because WCAG's rule for content that appears on hover or focus (1.4.13) asks that it stay, can be dismissed and can be reached by the pointer. Today's figure at the line's end is never changed by a reading. The label stays inside the chart's width.
- *Reduce motion and print.* Nothing in Read is animated, so reduce motion leaves it on (S23). A reading's marks are left out of print (S05).
- *Cost:* the list 116 to 600 bytes a chart and the data 30 to 175 (measured on 94,256 charts; "Bytes"); 1,053 bytes of rules; about 6,100 bytes of script as the demo wrote it, before these findings' additions.

**4. Carry (noticeable; the last step; can be dropped whole).**

- *For a shopper:* the thing tapped is visibly the thing that opens.
- *What is seen:* from a store's list, the row's product name and its small green label travel to the product page's name and label in 0.3 s, and back on Back. From a search result the name travels alone: a result has no label (`search.js:339-342`). The page under them changes in place, the old one out in 0.12 s and the new one in over 0.22 s. The header's band stays where it is; its store line changes with the page.
- *How:* the browser's own page-to-page transition (`@view-transition{navigation:auto}`), inside the motion rule. A browser without it changes pages as today.
- *Only this route (S11).* That one line opts every same-site page change in. So the script, on the page being left, skips the transition unless the page change is the tap it named, or a Back to a store page whose row is still named. Every other route changes as today: the method, basket and record pages, browse, a new tab, a reload, the scanner. With the script blocked nothing is skipped, and every page change is the short cross-fade (S05).
- *One right pair (S12).* Only a plain tap counts: the main button, no modifier key, a link that opens in the same tab, not cancelled by anything else. The script names the tapped link and its row's badge. The product page names its shown part's label only when that part is the tapped row's store type and has a Deal or No deal label; otherwise the name travels alone. Names come off once the page is left or the tap comes to nothing. Press is cancelled for the carried label alone, so a part opened later is still pressed.
- *Back (S13).* The pair travels back only when the browser brings the store page back whole, with its row still named. A store page built again has no named row and changes as today. Nothing is stored for it.
- *The real cost (S14, C4).* The product page must be arranged, its store type's part chosen and its label named, before its first frame. So the script tag on product pages, and only there, gains `blocking="render"`: 18 bytes with its space (M02). Every other page keeps today's tag. In a browser that honours it, a product page's first paint waits for the script, so the step measures first paint on a cold and a warm load against the commit before it, and is dropped if the cost is more than the owner allows ("Before and after each deploy"). It also buys something: a product page no longer paints all nine parts before the script closes eight.
- *The tag's form is pinned in more places than the shell and the check (C4):* "Tests and planted bugs" names them.
- *Browsers (S15).* UNVERIFIED this revision: which browsers have page-to-page transitions, the events the script uses and the tag's attribute. The review's S15 gives the sources to read; the step reads them again and names the versions. Whatever they say, a transition that is unsupported, skipped or failed never delays a link or changes where it goes: the test taps a link in each case.
- *Cost:* 479 bytes of rules; about 1,600 bytes of script as the demo wrote it; 18 bytes a product page.

### The five touches (rounds 2 and 3)

**F3, bold. The back of the ticket** (a product page's and a store page's fold-outs).

- *For a shopper:* the fine print opens like the back of the same ticket. Closed, a fold-out ends in a dashed seam with a small corner turned in at the page's edge. Open, the seam is a solid rule and the corner has straightened into a rule down the edge, beside the words. The words appear at once; the heading does not move.
- *How:* the stylesheet alone, on the browser's own fold-out. The corner is a small box the stylesheet draws, turned a quarter turn in 0.12 s inside the motion rule; no height is animated. The fold-out's own marker and focus ring stay. It dresses every fold-out on those pages: "How this is worked out", "How a deal passes", and the new dated list.
- *Cost:* 659 bytes of rules (637 on the demo's). No script, no markup.
- *Tests and planted bugs:* closed and open differ with nothing moving (dashed, solid); the move is the corner's `transform` alone and sits in the motion rule. Planted: the move outside the motion rule; the open seam left dashed.

**B4, bold. Pull a ticket off the rack** (the front page's nine store labels; in place of F1).

- *For a shopper:* each store label has a small corner cut on the slant. Under a finger the corner peels back further and shows the paper's unprinted side; the name stays put. Lifting the finger opens the store exactly as today: nothing is held open to show the peel, and a quick tap may show one frame of it.
- *How:* the stylesheet alone: one drawn box on each label and the browser's pressed state; the 0.12 s easing sits in the motion rule, and without it the corner simply has two sizes. "Your store" is unchanged.
- *Cost:* 483 bytes of rules (632 on the demo's, which wrote the corner twice). No script, no markup.
- *Tests and planted bugs:* the corner takes no taps and covers neither the words nor the focus ring; the label's link and size are today's. Planted: the corner taking the tap; the easing outside the motion rule.

**B2, bold. The receipt printer** (a store page's search; in place of F2).

- *For a shopper:* the search box sits over a dark slot, a printer's mouth, there before a letter is typed. Matching names come out under it on one pale strip with a toothed lower edge, a dashed rule between names, the barcode's digits spaced out. Type on and the same strip is set again in place. The first names after an empty box come out of the mouth by 10 pixels, once, in 0.2 s; later keystrokes move nothing.
- *How:* the stylesheet, on the results box the script already makes. The results box is right under the search box, before the scan button, since 31 December 2026 (it went after the button before). One thing changes in the script: it marks the first names that follow an empty box. The script makes a results box on product pages too, for the scanner's failure lines (`startScan`): the strip's rules name the search box's neighbour, so no printer is drawn there. Since the same day the front page has a search box too, and on a day whose pages show English names a line of small print stands between a box and its results: whether the front page gets the strip, and the rules' selector, are this step's to settle.
- *Beside Carry, not in its place (the owner, 2026-12-04).* B2 acts as results appear, Carry on the tap. A search runs only on a keystroke (`search.js:559`), so a store page built again on Back prints nothing by itself, and one brought back whole keeps its strip without playing again. The step checks both in a browser.
- *Cost:* 1,002 bytes of rules (963 on the demo's, unscoped); about 600 bytes of script as the demo wrote it.
- *Tests and planted bugs:* the results box follows the search box and the scan button follows it; the mark is set once for an empty box's first names and not again until the box is emptied; no strip on a page with no search box; long Hebrew and Latin names wrap inside the strip. Planted: the mark set on every keystroke; the strip's rules reaching the front page; the nudge outside the motion rule.

**F8, quiet. A blank slip** (the same strip, waiting).

- *For a shopper:* while a search is really waiting, a short blank stub of paper hangs from the mouth with a broken lower edge. When the answer comes the strip is set: names, or the search's own words ("Nothing found…", "Could not reach the site just now…") on a short slip with the strip's toothed cut. A search answered at once shows no stub.
- *How:* the script marks the results box as busy when a lookup has been out for 0.2 s, and takes the mark off when that lookup's answer is written (`search.js:543-553` writes only the latest lookup's answer, so an older answer cannot end the wait). The stub shows only while the box is empty, so names already printed stay while a longer query is looked up. The existing announcement is unchanged.
- *Not yet seen together.* The owner picked F8 on round 2's strip, and round 3's B2 replaced that strip; the demos never showed the two at once. The stub above is this revision's reading of F8 on the printer. The owner reads it on the built page.
- *Cost:* 166 bytes of rules (written for this revision; 492 on round 2's strip); script 250 to 350 bytes (estimated).
- *Tests and planted bugs:* no mark for an answer inside 0.2 s; the mark off when the latest answer lands, never by an older one; a failure reads as a failure. Planted: the mark set at once; the mark cleared by an older answer; the stub shown over printed names.

**F6, bold. The scanner's quiet lock** (the scanner's view).

- *For a shopper:* four ink corner marks frame the aiming area, in place of the dashed rectangle. When the site answers that it has the product's page, and only then, the corners join into a whole frame in 0.1 s. A code the site has no page for locks nothing.
- *How:* in the scanner's own stylesheet, which loads on the first tap. The corners are the aiming box's edge cut down to its corners, an ink stroke between two paper ones so they show on any picture. The whole frame is a second drawn box that the script shows at the site's answer (`scan.js:404-406`). Until G5 ships, the lock is seen only in the moment before the page opens, and never delays it. With G5 it stays while the picture is held.
- *The scanner's rule changes.* `barcode-scanner.md:30` says "no motion", and three of the view's tests change: `tests/test_scan_look.py:82` (no motion), `:57` (every rule starts with the view's own class, which a motion rule and its keyframes do not) and `:139` (the stylesheet's size). The first two become this design's motion tests; "Bytes" has the third.
- *Cost:* 885 bytes in the scanner's stylesheet (859 on the demo's); script 70 to 160 bytes (the idea's estimate).
- *Tests and planted bugs:* in the scanner's harness, a lock after a page answer and none after "no page", an unreached site or a closed view. Planted: the lock at the first read; the lock on "no page"; the easing outside the motion rule.

### The four from the last round

**G1, bold. Lay the ruler** (a product page's chart).

- *For a shopper:* after the line is drawn, a hairline is laid across the chart at today's price, from today's dot back to the axis. A short mark stands on the date line under each earlier day the product cost that much or less, and the key counts them: "23 days this low". A new low has a clean ruler and no marks. The chart then shows what a shopper asks of a sale: has it been this cheap before, and how often?
- *What it is, and is not.* The idea's first pitch, "if the ruler touches the old line it isn't a deal", was wrong, and was corrected before the demos. A Deal is the usual price less today's price at ₪1.00 or more (`verdict.py:96`), so a Deal's chart can carry marks. The marks are the days the page's "Last this low" line looks over: the tracked days with a price at or below today's (`verdict.py:194-195`). Where the label's reason prints a count ("It's been ₪22.90 or less on 23 of the 32 days tracked.": a No deal with nothing saved, `words.py:439-441`), the key's count is the same number. A Deal's reason is "Usually ₪129.90, sales included" (`words.py:437-438`) and prints no count; the key's is then the page's only one.
- *Where:* every chart with a price today. With none (not sold, a sale price not read, too few files) there is no ruler.
- *It changes the still chart.* With reduce motion, in print, and on every page once it has played, the ruler and its marks are simply there. Neither is a second price series: the ruler is one level, like the usual-price dashes, and the marks stand on the date line, like the ticks of unread sale days. Where the ruler lies within 6 pixels of the usual price's level, the dashes are left out and their words stay, the chart's own rule for a line that runs that close (`chart.py:244`). That last rule is this revision's; the demo drew both.
- *How:* `chart.py` writes two paths into the lines' drawing and one entry in the key (a key is written where the chart had none: `chart.py:284-287`). The marks are one dashed stroke in the drawing's own units, half a day on and half a day off, so each keeps its day at any width; they are short ticks, not dots, because a day on a phone can be under 3 pixels wide. No script: the ruler waits on Trace's `arm` like the line.
- *Timing:* the ruler is laid in 0.4 s from 1.3 s after its chart starts, so it is down at 1.7 s; the marks then appear in 0.15 s, in by 1.85 s. That is past the 1.4 s rule, and the owner picked it so. (The demos' report gave 1.7 s for all of it; the marks' 0.15 s comes after.)
- *Cost:* 438 bytes of rules (524 on the demo's); 0 to 200 bytes a chart (measured on 94,256 charts; "Bytes"); no script.
- *Tests and planted bugs:* the marked days are exactly the tracked days with a price at or below today's; the key's count is their number; it equals the reason's count wherever the reason prints one; there are no marks exactly when the page says "Lowest in the … days", and otherwise the last mark is the day "Last this low" names (`words.py:463-470`); no ruler without a price today; no mark under today or under a day with no price; the ruler's height is today's dot's. Planted: an equal price not marked; today counted; a day with no price marked; the count taken over every tracked day; a ruler with no price today; the ruler at the usual price's height. In the stylesheet's tests the ruler's two animations are the only ones allowed past 1.4 s, pinned at 1.7 and 1.85.

**G5. Snap and stick** (the scanner).

- *For a shopper:* scan a product and the answer is stuck on it. On a read the picture holds still and a white label over the barcode says "Looking up 729…". When the site answers, the label takes the picked store's verdict in its colours ("DEAL · ₪20.00 off", "NO DEAL", "No sale today"), the store type above it and the product's name and today's price below, pressed on in 0.3 s. The label is a link: a tap opens the product's page. "Scan next" lets the picture go, and the label joins a pile of up to five small labels at the foot of the picture, each still a link. Five products in an aisle can be compared without leaving the scanner.
- *The pile holds labels, not pictures (the owner).* Each is a small label in its verdict's colours and words, named for a screen reader by product and verdict. So the scanner's own "no picture, frame or code is stored or sent" and the method page's "no picture is sent or kept" stay true (`scan.js:55`, `pages.py:669`). The pile is emptied when the view closes. The demo piled pictures and let its drawn picture drift; neither is built. The owner leans to this pile and reads it again on the built page.
- *What changes for a shopper.* Today a read whose page the site has opens that page at once (`scan.js:404-408`): "the page opening is the answer" (`barcode-scanner.md:28`). After G5 a read never opens a page by itself. The label is the answer and a tap opens the page: one tap more for a shopper who wanted the page, none for one who wanted the verdict.
- *Green in the scanner.* A read still gives no sound, no vibration and no flash. Green appears only as a Deal's label once the verdict is known, so green stays a deal's colour (`barcode-scanner.md:28`).
- *How.*
  - *The verdict needs the page.* Today the scanner asks only whether the page is there (`search.js:157-159`). G5 fetches the page itself, 5 to 32 KB a read before compression on the demo's twelve pages (a product page may hold 45,000 bytes), and reads the picked store type's part from it: its label's kind, its verdict's words, its price. The hand-off between the two scripts gains the page's text.
  - *No answer to stick.* No store picked: a white label, "Pick your store to get an answer". Not sold at the picked store: the site's own "Not sold at … today". A part with no verdict: its own line. A code with no page: nothing is stuck, and the search's own line shows as today.
  - *Where the label goes.* The reader returns a box for each code; the scanner reads only the digits today (`scan.js:367-369`). The box is in the camera picture's own pixels and the view shows the picture cropped to its frame, so the box is carried through that crop and the label kept inside the frame. With no box the label sits at the frame's middle. The site's own reader library returns a box; the browser's built-in reader should by the same interface (UNVERIFIED).
  - *Holding the picture.* The video is paused; no frame is copied anywhere. The camera's minute still runs, and when it ends the camera goes off. The label and the pile stay until Close, and the "nothing was read in a minute" line is not said after a read. UNVERIFIED: what a paused picture shows once the camera stops; if a browser blanks it, the frame shows paper.
  - *Said aloud.* The view's state line, already read out as it changes, says the verdict ("At Rami Levy: DEAL · ₪20.00 off").
  - *Reduce motion:* the label appears without its press, and joins the pile without its 0.4 s move.
- *Cost:* 1,417 bytes in the scanner's stylesheet (measured on the demo's rules, which pile pictures; the labels' rules are not written yet); about 3,570 bytes of script as the demo wrote it, without the box's mapping; no page markup. A read fetches a page in place of asking for its headers.
- *Tests and planted bugs:* in the scanner's harness, with a made-up page for each kind of answer: a read holds the picture, asks once, and sticks the right words and colours for each of the three deal shades, a No deal, no sale, not sold and no store picked; no page ever opens without a tap; the label links to the page; "Scan next" piles at most five, newest last, and reading starts again; a code with no page sticks nothing and locks nothing; an answer that comes after the view closed is dropped; the pile is empty after Close; nothing is written to storage; the script names no canvas and copies no frame; the box's mapping at three crops, and the label inside the frame. Planted: the verdict read from the page's first part and not the pick's; a green label on a No deal; the page opened without a tap; six in the pile; the pile kept after Close; the label outside the frame.

**G6. Guess first** (the front page).

- *For a shopper, and for a hiring reader:* the site's name taken literally. Below the store labels a card shows one of the day's real promotions: the store type, the product's name, "On sale today: ₪22.90", and the site's own question, "Is it actually a deal?", over two buttons dressed as the headline's two labels. A tap presses the answer on, says "You said Deal. The history says No deal.", gives the reason and draws the chart. "Just show me" opens the same answer with no guess. Most promotions are not deals, so most "Deal" guesses lose: the site's point is made by doing.
- *Its place (the owner):* below the store picker and the front page's other main parts, so the headline, the owner's line, the scan button, "Your store" and the nine labels all come first. It sits before the four links, which stay the page's last line (the owner, 2026-12-05).
- *The answer's fold (this revision's change from the demo).* In the page's own markup the answer sits in a browser's fold-out, closed, whose heading is "Just show me". With the script blocked the card shows the promotion and the question, and one tap on the fold-out shows the whole answer, so every fact is in the page (`store-first.md:39`). With the script the two guess buttons appear, and a guess opens the same fold-out and writes the "You said" line. The demo wrote the answer open and had its script hide it. That works only when the script runs before the first frame; the demo's did, the site's does not, and a first frame could show the answer and then take it away. A closed fold-out cannot.
- *The moves are the stylesheet's.* Opening the fold-out lays out the label and the chart for the first time, which starts the label's slap and the chart's trace.
- *Which promotion each day* (the owner, 2026-12-05: this plain draw):
  - *The store type of the day.* The five chains take a day each in the picker's order (`pages.py:140-142`), and a chain with several store types shows them in turn. No chain is shown more than another.
  - *Which promotions can be shown.* One the store type checked today (`verdict.py:271`) that got a Deal or a No deal, with no condition (no club, card, quantity or minimum spend: `words.py:451`), sold by the unit, with a chart. So the card's price is one anyone gets for one item.
  - *The draw.* Of those, the product with the lowest SHA-256 of the day's date and its barcode. The day and the files fix it; every build of that day gives the same card; no clock is read. It is a plain draw: Deal and No deal come up as often as they do in that store, and nothing is hand-picked.
  - *None to show.* The next store type in turn; if none anywhere, no card that day.
  - The method page states the rule.
- *The front page's price rule changes.* Today the front page shows no price, so it carries none of the four phrases every page with a price must, and the site check asks none of it (`pages.py:26-27`; `check.py:86-87`, `:341-343`; `tests/test_shop_check.py:326`). The card shows prices. So the front page carries the full sentence (`words.py:151-153`, 280 bytes) under the card whenever it shows a card, the site check holds `index.html` to the four phrases whenever it shows a price, and that test turns round. The card names no chain as dear or cheap (`shopper-site.md:48`): it shows one promotion's own history.
- *Words.* Checked against the banned list (`words.py:156-158`, `shopper-site.md:136`): no "real deal", no "fake", no "you save". No score, no streak, nothing stored.
- *The card's chart* is the product page's own chart for that store type, from the same function, without its table, its dated list and Read's data. "Open its page" leads to all three.
- *Keys and screen readers.* The buttons are real buttons. After a guess, focus moves to the answer and the "You said" line is read out.
- *Cost:* 2,450 bytes on the front page for the demo's card and 280 for the sentence (3,985 today, so about 6,700); 1,171 bytes of rules (1,204 on the demo's); about 1,300 bytes of script as the demo wrote it, less in the fold-out form (estimated). The build keeps the lowest draw for each store type as it passes; no second pass.
- *Tests and planted bugs:* the draw is a function of the day and the promotions alone; five days show five chains, and a chain's store types come in turn; a conditional promotion, a part with no verdict or no chart is never drawn; an empty store type falls to the next; no card, no sentence and no phrase asked when none can be shown; the answer is inside a closed fold-out and the buttons are hidden in the markup; the card's verdict, reason and price are the product page's for that store type; the link leads to a page of the build. In the script's harness: the buttons appear; each of the four pairs of guess and answer writes its sentence; "Just show me" writes none; nothing is stored. Planted: the answer written open; the buttons shown without the script; the sentence's answer taken from the guess; the draw by first barcode; a conditional promotion drawn; the turn stuck on one chain; the sentence left off; a banned phrase in the card.

**G7. The label, taken apart** (the method page).

- *For a shopper, and for a hiring reader:* the method page opens on a picture of the method. One real label of the day is drawn as five layers seen from above at a slant and taken apart, each level with a line that says its rule in the page's own words:

  > **DEAL · ₪20.00 off** The sticker. Today's price is ₪1.00 or more below the usual price: here ₪20.00.
  > **₪109.90 today** The lowest sale price among today's promotions that count.
  > **₪129.90 usually** The middle of the tracked days' prices, sales included.
  > **32 days tracked** Each day, the lower of the listed price and the sale price: ₪129.90 on 22 days, ₪109.90 on 10.
  > **The price files** Rami Levy's price and promotion files of 3 December 2026, collected by 12:03 Israel time.

- *The right rules.* The layers are the product page's rules (S0 to S4 of `docs/store-first.md`, in the words of `words.py:208` on), not the front list's, which the idea's first sketch named.
- *Real, and dated.* The product's name links to its page, beside the store type and the day. The label is a Deal drawn by the card's rule from the same store type's listed deals (`verdict.py:266`), among those whose tracked days hold at most three different prices, so the fourth line stays short. When that store type lists none, the next in turn; when none does, the section is left out that day.
- *How:* the stylesheet alone draws it. The sticker stays under the heading, in sight from the first frame; the other four layers come away downward in 1.2 s as the page opens, each landing level with its line. The words are an ordered list in reading order, real text; the drawing is hidden from screen readers. With reduce motion and in print the layers are already apart. It has its own layout under 360 pixels and from 768.
- *Cost:* 2,046 bytes of rules (2,029 on the demo's): the largest piece, used on one page. 1,165 bytes on the method page (56,912 today). No script.
- *Tests and planted bugs:* the five lines' figures are the product page's for that store type and day; the two day counts add up to the days with a price; the list runs from the sticker to the files; the drawing is hidden from screen readers; no section when no deal is listed; the layers' resting place is apart, so reduce motion shows them apart; its one animation is 1.2 s. Planted: the usual line showing the listed price; counts that do not add up; the drawing read aloud; the layers at rest in a stack.

### New words a shopper would see (drafts for the owner)

- **The dated list:** "What it cost each day"; rows "20 Nov to today: ₪22.90, on sale", "9 Nov: no price recorded", "8 Nov: on sale, price not read".
- **Read:** "17 Nov · ₪19.90 on sale"; "today · ₪13.90"; "no price that day"; "on sale, price not read" (the chart key's own words, `words.py:181`); the spoken name "Price by day at Rami Levy". The review offers "No price recorded for 17 November", "On sale; the price wasn't available" and "Check a past price at Rami Levy" (S22).
- **G1:** "23 days this low", "1 day this low".
- **G5:** "Looking up 729…", "Pick your store to get an answer", "Scan next", and the pile's spoken name, "Scanned just now".
- **G6:** "One of today's promotions, at Carrefour City"; "On sale today: ₪22.90"; "Is it actually a deal?" (the site's own); "Deal", "No Deal", "Just show me"; "You said Deal. The history says No deal."; "You said No deal. The history says No deal too."; "Open its page"; "Carrefour City's promotion, as listed in the morning's files."
- **G7:** "One label, taken apart", and its five lines above.

"No deal" is the verdict; "No Deal" is the site's name and the headline's label (T04). No headline or label elsewhere changes.

### Constraints, and how each is held

- **The chart rule.** One step line, a sale a drop in it, the ₪ axis, the dates, today's price at the end; no second price series. G1 adds one level and marks on the date line to the still chart, the owner's pick; nothing else new is drawn at rest.
- **Reduce motion.** Every animation and every eased change sits in the motion rule, in the site's stylesheet and in the scanner's. The script asks the same setting before it arms a chart or moves a label to the pile.
- **What may change.** The site's own keyframes and eased changes touch `transform` and `opacity` only. Two limits to that claim. The browser's page-to-page transition makes moves of its own (it resizes and cross-fades its pictures of the two pages), which this rule does not cover (S11). And the rule says what may change, not that it is smooth: the ruler, the dot and the method page's layers move parts of a drawing, which a browser may repaint each frame (M08; UNVERIFIED either way, so "Before and after each deploy" has a performance trace).
- **Hebrew and width.** The pages stay English with right-to-left names. The trace follows the days, left to right as built; a carried name is left-aligned on both pages. No sideways scroll at 320, 390 or 1,280 pixels.
- **Contrast.** No new colour pair. Hairlines, spots, the ruler, its marks and the scanner's corners are ink on paper; "on sale" is the sale green on paper (5.44 and 10.95: `site-look.md:139`); the results strip is ink and second ink on the soft ground, two pairs the look's table already holds; the scanner's and the card's labels wear the verdicts' own pairs.
- **Storage.** None added; nothing is sent anywhere. G5 asks the site for a product's page, as opening it would.
- **No sound, no vibration** on a scan (`barcode-scanner.md:28`).
- **Dependencies.** None.

### What changes in the other designs

Each change lands with the step that needs it (S29).

**`docs/site-look.md`**

- **Line 188** becomes: "**Motion.** Things move as a supermarket's paper things do, each once. A chart's line is traced when it comes on screen and a ruler is laid at today's price. A Deal's or No deal's label, and the front page's DEAL and NO DEAL, are slapped on when first shown. On a product page up to 75.99rem, and on the front page up to 77.49rem, a label's first frames are cut at the page's main box, so the page never widens. A fold-out's corner, a store label's corner and the search's strip answer a press or the first names. What a shopper taps in a store's list is carried to the product's page. The method page's label comes apart. In the scanner the corners lock and a label is stuck on. Every animation and eased change is inside `@media screen and (prefers-reduced-motion:no-preference)` and changes `transform` or `opacity` only. Nothing loops; nothing lasts longer than 1.4 seconds but the chart's ruler (1.85); nothing answers hover but a chart's reading. In print and with reduce motion nothing moves. With the script blocked every page is whole and readable, and the stylesheet's own moves still play."
- **Line 65** loses "unchanged": the one script grows, and the scanner's loads on a tap as today.
- **Line 70**, "Any change to `search.js`", is struck for the pieces this design names.
- **Line 71** loses "Tap or hover on the chart" and "animation".
- **Line 190, print:** a chart's reading is left out of print.
- **Line 194, the front page:** the card after the picker, and the front page's price rule (G6).
- **Line 196, a store page:** the results strip directly under the search box, the scan button after it.
- **"What is drawn" (lines 228 to 241):** the ruler and its marks, the key's count, and the dated list under the table.
- **Line 244, its markup sample and test 4 (line 447):** five drawings, two of them stretched (the lines' and the pen's), neither holding text.
- **Line 453:** the stylesheet's cap becomes 31,500 bytes published (the owner, 2026-12-05).
- **The appendix and its byte line (565 to 567):** rewritten with every step that touches the stylesheet; `tests/test_look_appendix.py:28` holds the two equal.

**`docs/store-first.md`:** line 26's non-goal is struck, with a pointer here. Line 39 stands, and now also holds Read (by the dated list) and the guessing card (by its fold-out).

**`docs/shopper-site.md`:** line 54's "the one script, search, only finds pages" gains the moves this design names and the scanner's verdict label, each a fact its page already states without the script.

**`docs/barcode-scanner.md`:** line 28 ("the page opening is the answer" becomes the label; no sound, vibration or flash stands); line 30 (two moves are allowed, the lock and the label's press; the label wears a verdict's colours); line 55's size line for the view's stylesheet; "Where the button sits" (on a store page, after the results strip); and the method page's entry, which gains the label and keeps "no picture is sent or kept".

**The method page** (`pages.py`) gains the card's rule and G7's section. **The project's look rule** gains one clause: motion only as line 188 allows.

### Bytes

Three kinds of figure. Stylesheet rules are *measured*: once on the demos' rules with their switching classes taken off, and once on the rules as this revision writes them (S01's 199 pixels, the scoped selectors, no body cut, the fold-out card, and so on), which have not been run in a browser. Script bytes are the demos' source as written, comments in, since the site serves its scripts as written: *estimates* of what the build will write. Page bytes are *measured* on real pages.

**The stylesheet** (`look.css`: 21,936 bytes as written today, 5,524 compressed at gzip level 6; 21,980 as published, with the fonts' hashed names written in, which is what the cap's test reads: `tests/test_assets.py:159-163`).

| Piece | Demo's rules | As written here |
|---|---|---|
| The motion rule's own line | 60 | 60 |
| Trace (the split chart 129; the drawing) | 1,001 | 1,006 |
| Press (labels quiet, the slap) | 431 | 450 |
| Read (and the list's rule, print) | 991 | 1,053 |
| Carry | 480 | 479 |
| F3 bold | 637 | 659 |
| B2 bold | 963 | 1,002 |
| F8 quiet | 492, alone on round 2's strip | 166, on B2's strip |
| B4 bold | 632 | 483 |
| G1 bold | 524 | 438 |
| G6 | 1,204 | 1,171 |
| G7 | 2,029 | 2,046 |
| **Added** | **9,444** | **9,013** |
| **`look.css` as written** | **31,380** | **30,949** (7,504 compressed) |
| **As published** | **31,424** | **30,993** |

- Today's test holds the published file under 22,000 (`tests/test_assets.py:162`). The owner's cap is 25,500.
- **Every pick in passes 25,500 by about 5,500 bytes** (5,493 as written here, 5,924 on the demos' rules). The cap was set when the four moments were the whole design; they alone measure about 3,050 of the 9,013.
- **Decided (the owner, 2026-12-05): one cap of 31,500 on the published file, raised once, at step 1, every pick kept.** On the wire the stylesheet goes from 5,524 to about 7,500 compressed bytes, in the one request it is today. The other way to hold a lower line is to move one page's rules into a stylesheet of its own: G7's 2,046 bytes serve the method page alone, G6's 1,171 the front page alone. Each move saves under 500 compressed bytes, adds a request on its page and a new kind of file to the site check, and breaks "one shared stylesheet". If a lower cap matters more, the trim order is G7, then G6, then B2 with F8 (1,168, the store page alone); without all three the published file is still 26,608.

**The scanner's stylesheet** (`scan.css`: 941 bytes today, 441 compressed at gzip -9; it loads on a tap and the cap above does not count it).

| | Bytes | Compressed |
|---|---|---|
| Today | 941 | 441 |
| With F6 bold (885; 859 on the demo's) | 1,837 | 638 |
| With F6 bold and G5 (1,417) | 3,254 | 1,073 |

It has a line of its own, under 1,000 compressed bytes (`tests/test_scan_look.py:139`, `barcode-scanner.md:55`). F6 alone keeps it; G5 passes it by 73. Decided (the owner, 2026-12-05): 1,300, raised once, at G5's step (15), the first that needs it.

**The scripts** (estimates; no test caps either file).

| Piece | Demo's source, comments in | Code alone |
|---|---|---|
| Trace | 1,650 | 1,031 |
| Read | 6,102 | 4,947 |
| Carry | 1,600 | 1,115 |
| B2 | 609 | 412 |
| F8 (the demo's stand-in) | 336 | 284 |
| G6 | 1,316 | 963 |
| G5 (in the scanner's script) | 3,569 | 2,410 |

- `search.js`: 28,111 bytes today (9,495 compressed at gzip level 6); with the six pieces above about 39,700 (about 13,000).
- `scan.js`: 24,336 today (8,023 compressed); with G5 about 27,900 (about 9,300). F6's line or two are not counted.
- The review's fixes add to Read; the fold-out form takes from G6; G5's count has no mapping of the box. Each step measures its one whole file as built (M03).

**Product pages, against the 45,000-byte line** (`site-look.md:66`). Measured on every product page of a build of the 26 November day made on the Mac with today's chart markup: 25,335 pages, 94,256 charts, histories of up to 25 days. Each chart's days were read back from its drawn paths, so two prices a pixel apart can count as one stretch and the list's figures can be a little low.

| Piece | A chart | The largest page today (33,120; nine charts) | The page that ends largest (32,317 today) | The whole build |
|---|---|---|---|---|
| Trace's split | 114 or 115 | 1,035 | 1,035 | 10.84 MB |
| The dated list | 116 to 600 | 1,882 | 2,727 | 16.24 MB |
| Read's data | 30 to 175 | 443 | 650 | 3.99 MB |
| G1's ruler, marks and key entry | 0 to 200 | 1,061 | 1,093 | 11.70 MB |
| Carry's tag | 18 a page | 18 | 18 | 0.46 MB |
| **With every piece** | | **37,559** | **37,840** | **43.23 MB more** (305.9 MB today) |

- **No page of that build passes 40,000 with every piece in; the largest is 7,160 under the line.**
- On the twelve live pages of 3 December that the demos used (histories of up to 32 days), the largest goes from 31,781 to 36,648. The same product's page a week earlier goes from 30,082 to 34,342: a week of history added 1,699 bytes to the page as it is and 607 to these pieces.
- **The line is not safe as the history fills.** The oldest tracked day on these pages is 1 November 2026 and a page reads up to 90 days (`history.py:74`), so the histories are about a third full. The list grows by a row for each change of price. No build with 90 real days exists, so the largest page then is UNVERIFIED; an estimate from the growth above puts the worst pages near or past 45,000. The site check stops a page at 60,000, not 45,000 (`product.py:111`), and only the golden build's test holds 45,000 (`tests/test_golden_90.py:637-645`), on made-up days. Step 5 measures the golden build's largest page with the list before anything ships. A page that would pass the line keeps the latest days that fit (the owner, 2026-12-05: "Answered by the owner", 3).
- An older build on the Mac, of the 10 November day, is in the markup the site had before the look's redesign (`docs/site-look.md`). Its largest page, 39,264 bytes, is `store-first.md:87`'s figure and says nothing about today's charts.

**Other pages.** The front page: 3,985 bytes on 3 December, about 6,700 with the card and its sentence. The method page: 56,912, and 58,077 with G7's section. A store page: nothing new in its markup.

### Monthly cost

- **Storage.** On the 26 November build every piece together adds 43.23 MB a morning. Over the 30 days of old versions the site's bucket keeps, that is 1.30 GB held: about $0.03 a month at $0.025 a GB-month, the rate `site-look.md:481` uses and marks unverified. By piece: the list $0.012, the ruler $0.009, Trace's split $0.008, Read's data $0.003, the tag under $0.001. It grows with the page count (25,870 pages of every kind on 4 December) and with the history. The shared files grow by about 26 KB in all, stored once for each change to them.
- **The morning's run.** The build renders, checks and uploads about 14% more page bytes (43.2 MB on 305.9). Its effect on the run's time and memory is UNVERIFIED. Step 5, the first to add page bytes, measures a run on the Mac before its deploy (`docs/operations.md`, "Sizing", says what a Mac's measure proves), and the first morning's figures after it are read against the run's allowance.
- **Requests.** No new file and no new request on any page. A scan's read fetches the product's page in place of asking for its headers; a shopper who then opens the page has it already.

### Tests and planted bugs

Each piece's own tests are in its section. These are shared, or are what breaks first.

**What breaks, wider than the review said.**

- **The chart's tests (C2).** `_read` (`tests/test_chart.py:132-146`) unpacks the plot as exactly two drawings (`:143`) and checks the five parts' order. All 39 of its callers go through it, so the split fails every one of them, not only the shape test (`:351-363`: "four SVGs" and one of them stretched). `_read` learns the new shape and hands back the pen; the tests that read the price paths read them from the pen, and the grid and the usual dashes from the lines; every geometry, order and price case stays as it is. The planted bug that drops the chart's spoken summary quotes the line that changes (`scripts/mutation_check.py:3669`) and is rewritten with it. A new one gives the pen a spoken summary of its own: a chart read aloud twice.
- **The script tag (C4).** Its form is written in `shell.py:52` and `:80` and in the check's own words (`check.py:26-27`), and is pinned word for word in `tests/test_shop_pages.py:58` and `:627-628`, `tests/test_product.py:985`, `tests/test_golden_90.py:267-268`, `tests/test_search.py:216-217` and `tests/test_page.py:247`. `tests/test_shop_check.py:54` and the tests that use it (`:171`, `:355-366`, `:381`) follow the shell's constant and assume one form for every kind of page. Two planted bugs quote it (`scripts/mutation_check.py:2453`, `:3679`). The check today only takes the right tag out and refuses any other script (`check.py:331-333`): it never asks that the tag be there, or be there once. Step 16 adds both, by kind of page, and plants a missing tag, a doubled tag and the product's form on another page.
- **The others.** `tests/test_look.py:329-335` (no motion) is replaced by the tests below and keeps its two other checks, no `@import` and no outside file. `tests/test_assets.py:162` (the cap). `tests/test_look_appendix.py:28` (the appendix, with every stylesheet step). `tests/test_scan_look.py:57`, `:82`, `:139` (the scanner's view). `tests/test_shop_check.py:326` (the front page needs no phrase). The golden pages' pin, with every step.

**The stylesheets' rules, each a test and a planted bug** (S27), in the site's stylesheet and the scanner's alike:

- every animation, eased change, set of keyframes and page-to-page rule sits inside the one motion rule (planted: one outside; the existing planted eased change, `scripts/mutation_check.py:3516`, stays);
- a keyframe or an eased change touches `transform` or `opacity` only (planted: one moving `width`; one easing "all");
- nothing repeats: no count, no `infinite`, no alternating;
- delay and duration together stay within 1.4 s, but for the ruler's two;
- the cut's two halves and its hairline share one duration, delay and easing (planted: each of the three out of step, one at a time);
- **what may hide (C3).** The first design's "every rule that hides anything starts at `.arm`" could not pass its own stylesheet. The rule is: no rule or animation hides a chart's data, a label or a price at rest, or after its one move. Hiding lives in three places only, and the test pins the list: inside a keyframe's first stage, which always ends at the whole page; under `.arm`, which only the script sets and always takes off; and on things that are not data: the trace's hairline, Read's undrawn slider, the scanner's frame before it joins, and the look's own rules for the `hidden` attribute, phone-width dates and print (`look.css:14`, `:245`, `:312`). Before a deploy the same is read in a browser: with the script blocked, every chart, label and price is visible once the page has played (planted: a line hidden without `.arm`; `.arm` on the stylesheet's own rule for every chart);
- the caps, on the published file and on the scanner's compressed one.

**Trace.** The chart: which paths are in which drawing and in what order; the two drawings' units equal; the pen hidden from screen readers; one spoken summary; no text in either. The script, in its harness: armed only when wholly off screen; let go at a third; let go 0.4 s after first showing, also when it has left; once; all let go when the page is left; none armed with reduce motion on or with no report of what is on screen. Planted, one each: armed while on screen; the timer stopped on leaving; never let go on leaving the page; armed under reduce motion; a different share.

**Press.** The rules reach the front page's headline, a product's Deal and No deal labels, and nothing else: not a plain label, a badge, a store page's title or the scanner. The slap's angles, scale and times are pinned. Planted: the store page's title moving; a plain label pressed; the slap growing from its middle.

**Read.** In Python: for every day, the list's row, the data's run and the line's height say the same thing; today's is the verdict's price today; a carried day is "no price"; the rows cover every day once, newest first; the words are pinned. The site check holds C1 on the built site: a chart with `data-days` has its list. A page that would pass 45,000 bytes keeps the latest days that fit, the same days in the list and the data, with the last row "Earlier days: on the chart"; a page that fits is never shortened; the morning's figures count the pages shortened (planted: the list and the data cut at different days; a page that fits shortened; the last row left off). In the script's harness: each kind of bad data is refused and the chart left alone; a tap reads on release and a scroll reads nothing; the keys, Home, End and Escape; today's figure untouched; the slider named with its store type; nothing built for a closed part. Planted, one each: a day off by one; the sale mark dropped; a carried day shown at its carried price; today's price taken from the last tracked day; the list left off; a reading that clears on a timer.

**Carry.** A plain tap names one pair; a modified or cancelled tap names none; a search result names the name alone; a part of another store type gets no label; names come off; Back from a rebuilt store page changes as today; every other route is skipped; the tag's form by kind of page; nothing stored. Planted, one each: two labels named; a stale name left on; Press cancelled for every label; a route not skipped; the tag on a store page.

**Build mechanics (M09).** `search.js` is edited around its table of letter escapes by script, never retyped; after each edit the file is still plain ASCII and no planted bug is stale. The site's script and the scanner's share one set of names (`scan.js:132-133`), so no new name may meet one of the other's. The demos' class names are stand-ins: one, `low`, already names a cell of the basket's table (`look.css:233`).

### Build order

Each step is its own deploy, on the owner's go, smallest risk first: the stylesheet alone, then plain markup, then the script, then pages whose rules change, then the scanner, then Carry.

Every step changes a file the golden pages pin: the stylesheet's and the scanner's files are named in every page by a hash of their bytes, and the golden pin catches a change to them and to the script (`assets.py:15-26`). So **every step runs the full suite and repins the golden pages**. The last column says which of the three shared kinds a step also edits by hand.

| Step | What ships | Shared file edited |
|---|---|---|
| 0 | No deploy. Three proofs for the plan: the stylesheet-first trace on the demo pages; the slap's first frame at 320 pixels; the golden build's largest page with the dated list | none |
| 1 | The motion rule's tests, the cap, and Press on product labels | none (the stylesheet) |
| 2 | The front page's slap | none (the stylesheet) |
| 3 | F3, the fold-out's corner | none (the stylesheet) |
| 4 | B4, the store label's corner | none (the stylesheet) |
| 5 | The dated list, measured first | a page template; the site check |
| 6 | The split chart, standing still (S01's comparison first) | a page template |
| 7 | Trace's drawing | `search.js` |
| 8 | G1, the ruler | a page template |
| 9 | Read | `search.js`; a page template; the site check |
| 10 | G7, the label taken apart | a page template |
| 11 | B2, the receipt printer | `search.js` |
| 12 | F8, the blank slip | `search.js` |
| 13 | G6, guess first | `search.js`; a page template; the site check |
| 14 | F6, the scanner's lock | none (the scanner's two files) |
| 15 | G5, snap and stick | `search.js` (the hand-off's lookup) |
| 16 | Carry, with the tag on product pages | `search.js`; a page template; the site check |

Trace and Press are apart, so each can be judged alone (D9). Read comes after its list (D5). Carry is last and can be dropped whole.

### Before and after each deploy

Three deploys of headless frames are not evidence for this grade (S28). For each step:

- **Before, on the Mac.** Frames in headless Chrome at 320, 390 and 1,280 pixels in both themes: the first frame, a middle one, the last. The same with reduce motion on, in print, and with the script blocked. Chrome's device mode for phone widths. For a step with script: the script answered at once, late and never. For Trace, Read and Carry: a performance trace of the move, and first paint and largest paint on a cold and a warm load against the commit before it, the baseline written down first. A look in Safari and in Firefox on the Mac. A fresh review by a reader who has not seen the work.
- **The owner's bar for step 16.** A product page's first paint, cold, on Chrome's slow-phone setting, no more than 100 ms later than the commit before it (proposed; the owner's number).
- **After.** The owner's read on a phone, on the live site, the day the step reaches it: the home network keeps the phone from a server on the Mac. The first morning's run figures against its allowance. A step judged wrong is one revert, live with the next morning's run.
- **Not built: a private preview on a phone before each deploy,** as the review asked. It needs a host the project does not have. The site is still unlisted and reached by link, so a wrong step is seen by few for a day.

### The review's findings, one line each

"Taken" means resolved in the section named; "partly" and "not" give the reason.

| Finding | Taken up | Where, or why not |
|---|---|---|
| C1 | taken | "3. Read any day": the dated list |
| C2 | taken | "Tests and planted bugs": the chart's tests |
| C3 | taken | "Tests and planted bugs": what may hide |
| C4 | taken | "4. Carry"; "Tests and planted bugs": the script tag |
| S01 | taken | Trace: the split must not change the still chart |
| S02 | taken | Trace: who starts it |
| S03 | taken | Trace: letting go |
| S04 | taken | Trace: a chart's life |
| S05 | taken | Trace: still pages; Read's print; Carry with the script blocked; the new line 188 |
| S06 | taken | Trace: what moves and what stands |
| S07 | partly | the pen's contents and the no-cut fallback are stated; dashes across browsers stay the look's own open check |
| S08 | taken | Press: the slap's first frame, and its text |
| S09 | taken | Press: nothing is cut at the body |
| S10 | taken | Press: which labels, which rule, once a load |
| S11 | taken | Carry: only this route; "Constraints": the browser's own moves |
| S12 | taken | Carry: one right pair |
| S13 | taken | Carry: Back |
| S14 | taken | Carry: the tag on product pages only, measured first |
| S15 | partly | support is marked unverified and read again in step 16; the fallback is stated |
| S16 | taken | Read: one source |
| S17 | taken | Read: a chart that cannot be read is left alone |
| S18 | taken | Read: touch; real phones are the owner's read after the deploy |
| S19 | taken | Read: keys and screen readers |
| S20 | taken | Read: the reading stays |
| S21 | taken | Read: built on first use |
| S22 | partly | its wordings join the drafts; the owner's read is still open |
| S23 | partly | the browser's own setting is asked and listened to; Read stays on, since a mark under a finger is the finger's move |
| S24 | taken | "Bytes": the picked rules, measured |
| S25 | taken | "Bytes": every chart of a real build; the 90-day case flagged |
| S26 | taken | "Monthly cost" |
| S27 | taken | each piece's tests; "Tests and planted bugs" |
| S28 | partly | "Before and after each deploy"; no private phone preview |
| S29 | taken | "What changes in the other designs" |
| M01 | taken | the unpicked strengths are gone from the body; the picked values are stated |
| M02 | taken | 18 bytes, on product pages only |
| M03 | partly | script bytes are the demos' source, marked estimates; each step measures its whole file |
| M04 | taken | 114 or 115 bytes, measured on every chart of a build; the other form is not built |
| M05 | taken | a test pins the pen's height to the lines' |
| M06 | taken | the cap is raised once, on published bytes; the appendix's byte line with each step |
| M07 | not | it is about the demos' own switches, which do not ship; the picks are recorded in words |
| M08 | partly | "Constraints" says what the rule does not promise; a performance trace is in the deploy checks |
| M09 | taken | "Tests and planted bugs": build mechanics |
| T01 | taken | the hairline is named as the box it is |
| T02 | taken | "the price history" |
| T03 | taken | the tag changes only if Carry ships |
| T04 | partly | "No deal" and "No Deal" are kept apart; sections are named by heading, with today's line numbers |
| D1 | not | the owner judged the motion on demos and picked it; the still page stays every fallback |
| D2 | not | the picks stand; G1 and G6 put the data's own argument beside the motion |
| D3 | not | Trace stays noticeable, the owner's pick; its wait is bounded and each number is one edit |
| D4 | partly | the slap stays; the body's cut goes and the first frame must fit |
| D5 | partly | Read stays; its list ships first, as its own step |
| D6 | partly | the tag changes on product pages only, measured first; Carry is last and can be dropped |
| D7 | not | one script and one stylesheet stay: about 3,500 more compressed bytes of script (estimated) cost less than a second file's request and its checks |
| D8 | not | the two-box cut stays, with its box fixed (S01); the other form was never measured |
| D9 | partly | Trace and Press ship apart and every piece is its own deploy; no private preview |
| N1 | not | the owner's decision; G6 puts one real promotion on the front page |
| N2 | taken | as C1's dated list |
| N3 | queued | its own work (the owner) |
| N4 | not | the owner's decision |
| N5 | queued | its own work (the owner) |
| N6 | not | the owner's decision |

### Answered by the owner

Three answers a plan needed. The owner took each recommendation on 5 December 2026.

1. **The caps.** With every pick in, the stylesheet is about 31,000 bytes published against the cap of 25,500, and the scanner's is 1,073 compressed against its 1,000. *Decided, as recommended:* 31,500 and 1,300, each raised once. "Bytes" has the reason and the trim order for a lower line.
2. **The guessing card's promotion, and its place.** *Decided, as recommended:* the rule in "G6": the chains a day each, a plain draw by the day's date among promotions with no condition, stated on the method page; and the card between the store labels and the four links. A hand-picked or half-and-half draw would look better some days and would not be honest about how often a promotion is a deal.
3. **What gives when a product page nears 45,000 bytes as the history fills.** *Decided, as recommended:* the dated list and Read's data are written whole while a page fits. A page that would pass the line keeps the latest days that fit, the same days in both, so the script never reads out a day the list does not state, and the list's last row says so ("Earlier days: on the chart"). The morning's figures count the pages shortened. The other choices are to raise the line, or to drop the list's oldest rows on every page.

The revision's own changes from the demos, accepted by the owner on the same day: the trace started by the stylesheet (proved in a browser at step 0, with its fallback); the guessing card's answer in a closed fold-out; the reading that stays until dismissed, where the demo cleared it after 2.5 s; a third and 0.4 s for letting a chart go; Carry's render blocking on product pages only; B2's rules on the store page only.

Not blocking a plan, for the owner's eye on the built pages: the new words; F8 on the printer's strip, never shown together; G5's pile as labels, never shown; each accepted change above; and, before step 16, the bar for a product page's first paint.

### Rules argued against, and the owner's decisions

- **`store-first.md:26`, "Tap or hover on the chart" a non-goal** (owner, 2026-11-11, "fine for version one"). Proposed: lift it for Read. **Decided (2026-12-04): lifted.**
- **The stylesheet under 22,000 bytes** (`site-look.md:453`). Motion rules must be there at first paint, so a second stylesheet on a tap, the scanner's way, cannot carry them. **Decided (2026-12-04): 25,500 bytes.** This revision argued it again: the picks made after that decision need about 31,000 (question 1). **Decided (2026-12-05): 31,500 bytes, every pick kept.**
- **The one script tag's exact form** (`check.py:26`). Carry needs `blocking="render"`. **Decided (2026-12-04): approved if Carry ships.** This revision narrows it to product pages, the one kind that needs it. **Accepted (2026-12-05).**
- **"Transform and opacity only"** (a constraint the design was given). Followed. A cheaper markup for Trace, a clip animated inside the one drawing, was set aside because it moves a property that constraint rules out; its saving was never measured.
- **The scanner's stylesheet under 1,000 compressed bytes** and **its "no motion"** (`barcode-scanner.md:55`, `:30`). F6 bold and G5, both picked, need the second lifted and G5 the first raised (question 1). **Decided (2026-12-05): 1,300 compressed bytes; "no motion" gives way to F6 and G5, picked 2026-12-04.**
- **Nothing lasts longer than 1.4 seconds** (this design's own). **Decided (2026-12-04): G1 bold runs past it.**

### Not built

One line each; the owner's reason where one was given.

- **F1, the shelf rail:** B4 answers the same press on a store label.
- **F2, search that sets type:** B2 sets the same strip.
- **F4, a hand-set front page, and F5, the chart as a price card:** the owner's slap and Trace stay.
- **F7, a finger index for browse; F9, the night edition; F10, the method page as a proof sheet:** dropped.
- **B1, B3, B5, B6, B7, B10:** the earlier pick won over each: product Press, the slap, Trace, F6, F8 and F3.
- **B8, a Hebrew letter becomes the page, and B9, dark mode after closing:** dropped; the page as today.
- **G2, sticker over label:** "there's nothing under the sticker".
- **G3, the name answers:** dropped.
- **G4, one dot each:** "unnecessary".
- **G8, overnight rewrite; G9, tear-off morning; G10, next store peeking; G11, sale scars; G12, this morning replayed:** dropped without a demo.
- **G5's pile of pictures and its drifting picture:** the pile holds labels; the drift was the demo's stand-in for a hand-held camera.
- **N1, N4, N6:** not taken up. **N3 and N5:** queued as their own work, outside this design.
- **Also not built:** search results settling one by one; a fold-out's height easing; hover lifts; counting numbers; sound or vibration on a scan (`barcode-scanner.md:28`); a private phone preview; a clip-path trace.

### The owner's picks (2026-12-04, on the demos)

The record of the owner's decisions, as made.

**Round 1, the four moments.**

1. Trace: noticeable.
2. Press: quiet on product labels; on the front page's headline the stronger slap (section "2. Press"), over noticeable.
3. Read any day: in; the non-goal of `store-first.md:26` and `site-look.md:71` lifted.
4. Carry: in, noticeable, built last.
5. The stylesheet's cap: 25,500 bytes.

**Round 2, the small touches** (the reviewer's F1 to F10, below; picked on demos, 2026-12-04).

- Kept: F1 the shelf rail, bold; F2 search that sets type, quiet; F3 the back of the ticket, bold; F6 the scanner's quiet lock, bold; F8 a blank slip, quiet.
- Dropped: F4 and F5 (the owner's slap and Trace stay), F7, F9 and F10.

**Round 3, bolder ideas** (B1 to B10, below; picked on demos, 2026-12-04).

- Kept: B2 the receipt printer, bold, in place of F2 (both set the same results strip); B4 pull a ticket off the rack, bold, in place of F1 (both answer the same press on a store ticket).
- The earlier pick won over B1 (product Press, quiet), B3 (the headline's slap), B5 (Trace), B6 (F6), B7 (F8) and B10 (F3).
- Dropped, the page as today: B8 and B9.
- B2 sits beside Carry, not in its place (the owner, 2026-12-04): they act at different moments, B2 as results appear and Carry on the tap. From a search result Carry moves the name only, since a result has no label (`search.js:339-342`); the build checks that B2's nudge does not replay when Back returns to the store page.

**Round 4, a fresh-eyes ideas round** (G1 to G12, below; picked on demos, 2026-12-04).

- Kept: G1 lay the ruler, bold (it ends 1.7 s after the page opens, past this design's 1.4 s; the owner picked it so; as measured for this revision, the ruler is down 1.7 s after its chart starts and its marks are in by 1.85 s); G5 snap and stick, without the demo's drifting picture; G6 guess first, placed below the store picker and the front page's other main parts; G7 label taken apart.
- Dropped: G2 sticker over label ("there's nothing under the sticker"), G4 one dot each ("unnecessary"), G3 the name answers, and, unseen, G8 overnight rewrite, G9 tear-off morning, G10 next store peeking, G11 sale scars, G12 this morning replayed.
- G5's pile holds the scanned products' labels, not photos, so the scanner's and the method page's "no picture is kept" stands (`scan.js:55`, `pages.py:669`); the owner's lean, not certain, to read again on the built page.

**Read without the script** (the review's C1; the owner, 2026-12-04, on the recommendation). Each product page carries a dated list of the price's changes under its chart, in a fold-out (the review's N2, its changes only, not every day), so `store-first.md:39` holds; its bytes measured on the largest real page first, against the 45,000-byte line.

**The review's new ideas.** N3 and N5 queued as their own work; N1, N4 and N6 not taken up.

**The answers (2026-12-05), each as recommended** ("Answered by the owner").

- The caps: `look.css` 31,500 bytes published, every pick kept; `scan.css` 1,300 compressed.
- G6's promotion: the plain draw in "G6", the chains a day each, the rule on the method page; the card between the store labels and the four links.
- A product page that would pass 45,000 bytes keeps the latest days that fit, in its dated list and Read's data alike, with a last row saying so; the morning's figures count the pages shortened.
- The revision's own changes from the demos, accepted: the trace started by the stylesheet, G6's answer in a closed fold-out, Read's reading kept until dismissed, a chart let go at a third or 0.4 s, Carry's render blocking on product pages only, B2's rules on the store page only.

**Still open.** Read's new shopper words (drafts above), for the owner's read; every duration and easing is one number, tuned by the owner's eye on the built pages.

**On the built pages** (2026-12-06). Step 1's look: the quiet press could not be seen in use. In Chrome 158 it played, but three quarters of its 3% was over in the first 50 ms, while the page jumped to the part a badge opened, and at a phone's first load the open part's label sat below the screen. On a copy of the build with five strengths side by side (quiet; the demo's noticeable, 1.5° and 5% in 0.24 s; an in-between, 6% in 0.3 s; Bigger; the headline's size, 5° and 16% in 0.3 s) the owner asked for "even a bigger slap" and picked Bigger: 3° and 10% in 0.28 s, easing in ("2. Press"). Its cut at a product page's edge is the build's, measured ("A product page never widens"); the published stylesheet grows 78 bytes, to 22,263.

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
- **S04. Back, restored tabs and hidden charts lack a Trace lifecycle** (Trace; `site/motion.js:28–52`; `search.js:435–463`). A browser can keep the live page in its back-forward cache, including `.arm`/`.go`, observer and timers. An offscreen armed chart may return onscreen because scroll or viewport changed, and an in-flight animation may resume, finish or have captured a partial frame. Eight of nine charts on the sampled halloumi page start hidden; selecting another store type can reveal another zero-size chart that was armed at startup. Define which states are settled on `pagehide` and restored `pageshow`, whether a newly shown store chart animates, and what happens when the page is backgrounded or the preference changes. Disconnect observers and clear timers when no longer needed; test zero through nine charts, independent reveal and resize/orientation.
- **S05. Print and the script-blocked page need separate contracts** (Trace lines 39–40, replacement for `site-look.md:188`). Screen-only hiding should make Trace itself print still; the demo isn't proof: switching its mid-trace page to print left `animation-name:trace` and today's text at opacity zero. Read's outside-media label and marker need explicit print cleanup, including while focused or while a touch reading is held. With JS blocked, CSS-only Press can still animate and CSS-only Carry can still opt into a root crossfade; Read does not exist. Distinguish “whole, readable document” from “no movement”; test each mechanism, not the demo's still toggle.
- **S06. Trace does not always go from a price on day one to a price today** (Trace, lines 10, 29, 35–38; `chart.py:186–200,220–236,275–282`). The first tracked day can lack a price. The line can be dotted only across a short internal hole, jump a long one, and end well before today. An unread sale today has a tick and the word “today”, not a dot or a price. A sale can also have the usual height or already be running, not be a drop on today's boundary (`site-look.md:538`). The proposed rules hide or fade *all* of `.now`, including the only “today” date when no price exists, and delay the known end price despite “readable from the first frame.” Say what moves for each state; keep dates and today's factual endpoint visible, and do not imply a line or price where none exists. Include flat, leading/trailing, 7/8-day gap, ordinary/green dotted, unread-tick and no-chart cases.
- **S07. Clipping and dash behaviour have no still-mode fallback proof** (Trace, lines 36–41; `site-look.md:549`). The demo moves unread ticks as well as the four price paths (`_make/make.py:25`); the grid, usual-price dashes and axis stay put. Specify that split, path paint order, overlay/date-line stacking, coordinate alignment at fractional widths and the intended behaviour of stroke edges and dashes when clipping starts or ends. `overflow:clip visible` is a functional requirement: if rejected, the armed line need not be concealed and can paint outside its chart. Test feature failure, different pixel densities and `non-scaling-stroke` in Safari/Firefox as well as Chromium. The split avoids animating dashes; it does not prove that browsers paint them identically.
- **S08. No sideways scrollbar is not the same as a fully visible slap** (Press, lines 46, 49). At the first frame in Chrome, with the site font loaded, DEAL/NO DEAL's left edges were −5.1/−7.4px at both 320 and 390px. At 1,280px their bounds were 57.1–432.4 and 542.1–1,111.3px. At those sampled widths the document's scroll width equalled the viewport even after overriding the body clip; leftward overflow can be unreachable, so a zero-width-difference assertion misses the fault. The animation uses `backwards`: yellow is already enlarged and tilted from frame one, then holds for 220ms; it does not first arrive 220ms later. Check text, borders, collisions with “OR” and “?”, delayed and in-between frames, the remembered-store shortcut, fallback fonts, font swap, zoom/reflow and widths near the 48rem breakpoint. Fit the move inside its box.
- **S09. Body clipping masks unrelated overflow** (Press, line 49). CSS `clip` on an ordinary box does not itself make that box a scroll container, unlike `hidden`. On this site the root has visible overflow; [CSS Overflow §3.3](https://www.w3.org/TR/css-overflow-3/#overflow-propagation) applies the body's overflow to the viewport in that case, where `clip` is interpreted as `hidden`. Do not infer either that sticky will break or that every wide element stays usable. A shared body rule can cut off focus outlines, zoomed content and wide elements; the basket's sticky first column has its own `.table` scroller (`look.css:39,256`), so exercise it rather than assuming it is affected. Prefer a fitting transform, or a scoped hero solution with room for the sticker and focus. Never swap in body `overflow-x:hidden` as an untested compatibility fix.
- **S10. The Press selectors do not describe the selected targets** (Press, lines 44–49; demo `motion.css:49–60`; `ship/look-additions.css:46–52`). The mixed cut's `h1 .yes` also matches the green word on *store* pages (`site-look.md:195`). The product selector scales the entire `.tag`, including the plain price panel and barcode, not just its coloured part. Decide whether the moving object is the whole ticket or only the verdict; pin front-only strong targets, quiet Deal/No Deal on product pages, untouched plain labels and badges, and no movement inside the scanner. Verify address-bar/direct-load versus tab restore and the moment another store type becomes visible; stylesheet-only does not by itself mean once per visit.
- **S11. Carry opts in every route and animates more than the claimed object** (Carry, lines 51–56; `ship/look-additions.css:57–65`). Shared `navigation:auto` opts both pages in on eligible same-origin navigation, including links to the method, basket and record pages, not only store-to-product. The proposed pseudo-element rules only adjust durations: default root snapshots crossfade, the header can crossfade/change position as its store line changes, and the browser generates snapshot geometry animations (including group width/height). “The header holds still”, “nothing fades in” and “only transform and opacity change” are not warranted as blanket rules. Scope the route pair, explicitly keep the stable header still, and define the exception for browser-generated motion or remove it. Direct, reload, fragment, scanner, browse, search, new tab and other-origin paths need ordinary navigation fallback.
- **S12. Carry needs one *correct* named pair, not just two names** (Carry; `site/motion.js:60–81`). The demo assigns at most one source name and one badge per click and names one visible `.tag` at boot, so there is no inherent duplicate in that happy path. But a destination can have no matching verdict, a different store type, or a newly revealed section. A search result is a name and barcode, no `.badge` (`search.js:339–345`); a `store/…` source URL alone does not show the badge travelled. The click handler also doesn't check modifiers, target, `defaultPrevented`, or an actual snapshot, so cancelled/new-tab clicks can leave stale names. Use a single eligible source and destination matched by barcode and store type at capture time; clear names after capture/skip and suppress Press only for the label actually carried. [Duplicate rendered transition names abort the effect](https://developer.mozilla.org/en-US/docs/Web/CSS/view-transition-name).
- **S13. Back and Forward need a separate design, not just a reverse promise** (picks table and Carry). In the Chrome demo, a real click from the Rami Levy list to `7290005020353` produced a ready transition; Back restored the store page with `pageshow.persisted=true`, scroll position and the named row still present. That is exactly the state the click handler relies on. On a cache miss the store document is rebuilt and has no click-derived row name; it can also have changed results, filters or a removed/offscreen row. Specify how to re-identify the row on a valid restore, or deliberately skip the carry on a miss. Test cold and cached Back/Forward, restored scroll and focus, removed/reordered rows, and a user who switched store type while on the product page. If matching requires new session storage, the “none added” decision must be revisited.
- **S14. Render blocking has a broader cost than Carry's audience** (Carry, line 55; `shell.py:52,80`; `search.js:617–648`). In engines that honour it, a head script with `blocking="render"` delays paint until it executes: cold fetch, defer scheduling, parse and all its startup work, including unrelated changes to search, the store layout and the scanner button. `defer` is not a cure once rendering is explicitly blocked. An older Chromium can honour it without supporting cross-document transitions; reduced-motion users and direct loads get the cost with no Carry. [Chrome's instructions](https://developer.chrome.com/docs/web-platform/view-transitions/cross-document#render-blocking) explain the early listener requirement, not a requirement to block this whole script everywhere. Separate the first-paint problem from the transition problem and measure both before changing a shared tag.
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
- **M09. The shared-script working note needs acceptance checks** (line 125; `search.js:91–95`, `scan.js:130–136`). The escape hazard and shared classic-script scope are real, and the demo's closure is useful. Say to preserve the `NORMALIZE` block byte-for-byte, check the script's ASCII convention and run the changed mutation groups/staleness check. Update the exact assets and golden pins with a reason; don't repin away unrelated failures. No changes to the scanner's own dialog CSS are called for (`barcode-scanner.md:28–30`).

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

### New ideas for the feel (round 4): fresh eyes

A last round, from a reader who had seen none of the demos: only the look's design, the shopper site's design, this design's "The idea", and one line for each idea already shown. The test this round: freeze the page on a 390px phone; is the idea obvious with the page's own words and no extra caption? Twelve ideas came back, G1 to G12. The owner saw seven as demos (G1 to G7), each on top of the standing picks, and kept four; the design's body describes those four as they will be built ("The four from the last round"). Bytes are the demos' rules with their switching classes taken off, measured, unless marked; a demo's script figure is its code without comments.

Three claims were corrected before the demos. G1's pitch said a ruler that touches the old line means no deal; a Deal is the usual price less today's at ₪1.00 or more (`verdict.py:96`), so a Deal's chart can carry marks. G7's sketch named the front list's rules; a product's label rests on the product page's (S0 to S4 of `docs/store-first.md`). And the bytes left under the stylesheet's cap were fewer than the ideas assumed ("Bytes").

#### G1. Lay the ruler (kept, bold)

On a product page, as the chart's line finishes drawing, a hairline is laid across the plot at today's price, from today's dot back to the axis, and stays. A short mark stands on the date line under each earlier tracked day the product cost that much or less. A new low leaves a clean ruler; a price it has often been leaves a row of marks.

**Why it isn't generic:** A ready-made chart animation shows the data. This one draws the question a shopper asks of it: has it been this cheap before, and how often?

- **Quiet:** the ruler is laid in 0.2 s as Trace's hairline arrives, inside the design's 1.4 s; small marks; the key says "a day this low".
- **Bold (picked):** the ruler is laid in 0.4 s after today's dot is pressed on; taller marks; the key counts them ("23 days this low"). It is down 1.7 s after its chart starts and its marks are in by 1.85 s, past the 1.4 s rule; the owner picked it so.
- **On the demos:** on all six parts whose label prints a count ("It's been ₪22.90 or less on 23 of the 32 days tracked."), the marks equal it: 23, 23, 29, 27, 31, 29. A Deal's label prints no such count (`words.py:437-441`), so there the key's is the only one. The marks are ticks half a day wide, not dots: at 90 days on a phone a day is under 3 pixels. On a No deal whose price today is its usual price, the ruler lies along the usual price's level.
- **Build and cost:** `chart.py` writes two paths into the chart's first drawing and one entry in its key; the stylesheet lays the ruler with Trace's own class. 463 bytes of rules quiet, 524 bold; no script; 108 to 156 bytes a chart on the demos' pages (the demos' own measure), 1,009 on the largest.
- **Place:** after Trace, on every chart with a price today; it shows the days the page's "Last this low" line looks over.

#### G5. Snap and stick (kept, with a pile of labels)

Scan a product and the answer is stuck on it. On a read the camera's picture holds still; a white label over the barcode says "Looking up 729…"; when the site answers, the label takes the picked store's verdict in its colours and is pressed on in 0.3 s. A tap on it opens the product's page. "Scan next" lets the picture go and sends what was held to a small pile of up to five at the foot of the picture.

**Why it isn't generic:** A scanner is usually a button that leads somewhere else. Here the scanner gives the verdict itself, on the thing in the shopper's hand.

- **As shown:** a drawn picture stood in for the camera and drifted a little while live, so that holding still could be seen; "Looking up" was held 0.7 s by hand; the label sat over the barcode because the drawing's place was known; the pile held small pictures.
- **As kept (the owner):** without the drifting picture, and the pile holds the scanned products' labels, not pictures, so the scanner's and the method page's "no picture is kept" stand (`scan.js:55`, `pages.py:669`). The owner leans to this and reads it again on the built page.
- **What the demo could not show:** the verdict needs the product's page fetched, 5 to 32 KB a read, where today the scanner asks only whether the page is there (`search.js:157-159`); the label's place needs the reader's box for the code, carried through the picture's crop; with no store picked the label is white and says "Pick your store to get an answer".
- **Build and cost:** in the scanner's own stylesheet and script, which load on a tap: 1,417 bytes of rules and 2,410 of script as the demo wrote them; no page markup. Green shows only as a Deal's label once the verdict is known, so a read itself still flashes nothing (`barcode-scanner.md:28`). It needs a real phone to judge.
- **Place:** in the scanner, after F6's lock: the corners join when the site has the page, and the label says what the page says.

#### G6. Guess first (kept, below the store picker)

The front page shows one of the day's real promotions on a card: the store type, the product's Hebrew name, "On sale today: ₪22.90", and two buttons dressed as the headline's two labels under the site's own question, "Is it actually a deal?". A tap presses the answer on, puts the guess and the answer in words ("You said Deal. The history says No deal."), gives the reason and draws the chart. "Just show me" skips the guess.

**Why it isn't generic:** It takes the site's name literally, and a visitor acts out the site's point in five seconds. Most promotions are not deals, so most "Deal" guesses lose.

- **The rule it breaks, by its own account:** "the answer is readable from the first frame", on this card only. The card asks a question; product pages keep the rule.
- **As shown:** under the owner's line at the top of the page: one real No deal (₪22.90 at Carrefour City, "It's been ₪22.90 or less on 23 of the 32 days tracked."). With the script blocked the demo's card showed its answer outright.
- **As kept (the owner):** placed below the store picker and the front page's other main parts.
- **What the demo could not show:** the card was one fixed promotion; the build needs a rule for which promotion and which store type each day. It puts a price on the front page, which shows none today and is asked for none of the phrases a page with a price must carry (`pages.py:26-27`, `check.py:86-87`). Its words keep clear of the banned list (`shopper-site.md:136`).
- **Build and cost:** 1,204 bytes of rules, 963 of script, 2,450 on the front page (3,985 today), 1,550 of that the chart.
- **Place:** the front page, where a first-time reader lands; a returning shopper's "Your store" stays above the headline.

#### G7. Label, taken apart (kept)

The method page opens on one real label of the day, drawn as five layers seen from above at a slant and taken apart: the sticker ("DEAL · ₪20.00 off"), today's price, the usual price, the tracked days, the price files. Each layer sits level with one line that states its rule. The sticker stays under the heading; the other layers come away downward in 1.2 s as the page opens.

**Why it isn't generic:** An exploded drawing usually sells a gadget. This one explains a calculation, and every figure in it is a real product's on a named day.

- **As shown:** a Rami Levy label of 3 December 2026, drawn without perspective so each layer lands exactly one line lower; the lines are real text in an ordered list and the drawing is hidden from screen readers; with reduce motion the layers are already apart.
- **Corrected before the demo:** the layers follow the product page's rules, not the front list's.
- **Build and cost:** the build writes the section; the stylesheet draws and moves it; no script. 2,029 bytes of rules, the round's largest, for one page; 1,165 bytes on the method page.
- **Place:** the top of the method page, right after its title.

#### Dropped

- **G2. Sticker over label** (shown): the verdict as an askew sticker on a white label that says what "usually" means; a tap lifts it. The owner: "there's nothing under the sticker".
- **G3. The name answers** (shown): on a product page the half of the header's name that is not the verdict loses its label, and the phone's browser bar takes the verdict's colour. Dropped, with no reason recorded; on the demo a drawn strip stood in for the browser's bar.
- **G4. One dot each** (shown): under a store page's headline, a ring for every promotion checked and a green square for each deal. The owner: "unnecessary".
- **G8. Overnight rewrite** (not shown): a price that changed overnight blinks once, like an electronic shelf label. Dropped unseen.
- **G9. Tear-off morning** (not shown): the front page's date as a tear-off pad that keeps yesterday's sheet when today's prices are not in. Dropped unseen.
- **G10. Next store peeking** (not shown): swipe a product's label sideways through the stores, the next one's colour showing at the edge. Dropped unseen.
- **G11. Sale scars** (not shown): a label resting on a stack of edges, one for each past sale. Dropped unseen.
- **G12. This morning, replayed** (not shown): the morning's collection as five lanes of ticks landing in time order. Dropped unseen.

**Built from this round: G1, G5, G6 and G7,** as the design's body describes them: G1 with its timing stated, G5 with a pile of labels, G6 with its answer in a fold-out and a rule for the day's promotion, G7 with the product page's own rules.
