# Embedding search against word matching: the results (throwaway)

**Grade: throwaway.** One measurement, made by hand on 4 December 2026, as designed in [embedding-search.md](embedding-search.md). The search and report steps were rerun after fixes, and no number moved. Nothing here changes the site. The code is in `experiments/embed/`. The results files stay on the machine that ran them, under `data/embed/`, which git ignores.

## In short

- **Read these with their limits.** They are tuning-half numbers, from 945 test searches over 25,229 products (44,878 names). The 450 shopper-style searches were written by a model, not by shoppers. There are about 8 points of noise in each style. See "What these numbers may and may not claim".
- **Hebrew.** In the two Hebrew shopper styles, neither model was shown ahead of T, the no-model control (three-letter pieces of words). Both scored lower than T, by 2.0 to 7.5 points, and no difference is shown.
- **English.** The large model found the product in the first 10 for 16.8% of searches, against T's 1.7%. That is the one difference the design's rule states against T. The small model found 7.3%. The search before the word index found 0%, and so did the word index.
- **The blend.** Mixing T with the large model was not shown better than the better of its two halves in any style.
- **The writer saw the names.** The model that wrote the searches had been shown the products' published names. 81% of everyday searches and 94% of brand-or-variant searches share a whole word with their product's names. Echoed words could favour letter matching, but these searches cannot tell echoing from ordinary wording, and the figures do not show it helping T more than the large model.
- **The speed-index extra.** Separately, an HNSW index over the large model's vectors was built twice. It returned 94.2% and 93.9% of the exact ten nearest names.

## What was measured

A shopper types a search, and each of six methods ("arms") answers with at most 50 products, best first. A search counts as found when its product is among the first 10.

| Arm | How it ranks |
|---|---|
| A, before the word index | The search in commit 7ff9faf's code (the project's scorer calls it "today's search"): the products with a name that contains the text. |
| B, the word index | A's list, then the products where every search word starts a word of a name. This is the search in the repository's code at the commit named under "Files". |
| T, letter pieces | No model. Each name and search is cut into three-letter pieces, and rarer pieces weigh more. A name scores by the cosine of the two weighted sets. T is the control: without it, whatever spelling alone finds would be credited to a model. |
| S, small model | `intfloat/multilingual-e5-small` turns every name and every search into a vector of numbers. A name scores by the cosine of the two vectors, computed against every name (exact search). |
| L, large model | `intfloat/multilingual-e5-large`, the same way. |
| H, a blend of T and L | Reciprocal rank fusion: a product scores 1/(60 + its place in T) + 1/(60 + its place in L). |

In T, S, L and H a product scores as its best name does. Nothing was tuned: the models' prefixes come from their card, and the 60 from the fusion paper.

**The products** are the registry, the site's list of products. A store type is a kind of store a chain runs, such as Shufersal Deal or Carrefour Market (for a chain with one kind of store, the whole chain); there are nine. A product is a barcode that, on some day, at least half of some store type's stores with price files that day listed; once there, it stays. This run used the registry of 23 November 2026: 25,229 products with 44,878 distinct published names.

**The searches.** The project's test searches ([product-names.md](product-names.md), section 7) are split by product into two halves. The tuning half is used here. The held-out half is kept for the project's own final score, and nothing here used it: the loader drops its entries before any text is used. The tuning half has 945 searches for 400 products, in four styles:

- **Other chains' wording**, 495 searches for 250 products: another chain's published name for the product.
- **Everyday Hebrew**, **brand or variant** (Hebrew with the brand or the variant), and **English**: 150 searches each, one per product, 150 products.

The three shopper styles are weighted by how many of the nine store types list the product. The bands are one type, two to four, and five to nine; they hold 28%, 41% and 30% of the registry's products. The brackets give the middle 95% of 2,000 resamples of products.

## Found in the first 10

| Arm | Other chains (495) | Everyday (150) | Brand or variant (150) | English (150) |
|---|---|---|---|---|
| A, before the word index | 59.4% [54.2 to 64.2] | 21.9% [15.4 to 28.3] | 4.4% [1.2 to 7.6] | 0.0% [0.0 to 0.0] |
| B, the word index | 99.2% [98.4 to 99.8] | 26.1% [19.1 to 33.4] | 28.1% [21.2 to 34.9] | 0.0% [0.0 to 0.0] |
| T, letter pieces | 99.2% [98.4 to 99.8] | 33.5% [26.5 to 41.0] | 77.4% [70.4 to 83.9] | 1.7% [0.0 to 4.0] |
| S, small model | 99.0% [97.9 to 99.8] | 31.6% [24.4 to 39.0] | 69.9% [62.6 to 77.1] | 7.3% [3.5 to 11.5] |
| L, large model | 99.2% [98.4 to 99.8] | 27.1% [20.2 to 33.9] | 72.0% [64.8 to 79.0] | 16.8% [11.1 to 22.7] |
| H, T and L blended | 99.2% [98.4 to 99.8] | 30.5% [23.8 to 37.6] | 82.9% [76.9 to 88.8] | 9.3% [5.2 to 13.9] |

Rows A and B are the rows of the project's search scorer (`offline/names/score.py`), reproduced exactly (see "Checks"). T against B is not one of the comparisons fixed before the run, so no difference between them is claimed.

**The other depths:**

| Style, measure | A | B | T | S | L | H |
|---|---|---|---|---|---|---|
| Other chains, first 1 | 49.9% [44.7 to 55.0] | 84.2% [80.4 to 88.0] | 83.0% [79.3 to 86.6] | 82.6% [79.0 to 86.4] | 82.8% [79.2 to 86.4] | 83.0% [79.3 to 86.6] |
| Other chains, first 3 | 57.0% [51.6 to 61.8] | 94.1% [91.8 to 96.3] | 95.6% [93.4 to 97.5] | 95.4% [93.2 to 97.3] | 95.4% [93.2 to 97.4] | 95.6% [93.4 to 97.5] |
| Other chains, in the 50 | 60.2% [54.8 to 65.2] | 99.8% [99.4 to 100.0] | 100.0% [100.0 to 100.0] | 100.0% [100.0 to 100.0] | 100.0% [100.0 to 100.0] | 100.0% [100.0 to 100.0] |
| Everyday, first 1 | 2.3% [0.6 to 4.7] | 3.2% [0.6 to 6.2] | 5.5% [2.3 to 9.2] | 4.1% [1.2 to 7.1] | 3.4% [0.6 to 6.7] | 3.5% [1.1 to 6.4] |
| Everyday, first 3 | 10.4% [5.8 to 15.4] | 12.9% [7.8 to 18.4] | 14.5% [9.5 to 20.1] | 10.3% [5.6 to 15.4] | 11.5% [6.8 to 16.6] | 16.1% [10.7 to 22.3] |
| Everyday, in the 50 | 34.7% [27.2 to 42.6] | 44.7% [36.6 to 53.1] | 66.6% [58.8 to 73.8] | 58.3% [50.1 to 65.9] | 55.1% [47.1 to 62.9] | 65.2% [57.2 to 72.6] |
| Brand or variant, first 1 | 2.3% [0.6 to 4.7] | 15.8% [10.6 to 21.3] | 37.4% [30.0 to 45.1] | 31.2% [24.3 to 38.8] | 36.1% [29.0 to 43.7] | 38.4% [30.8 to 46.2] |
| Brand or variant, first 3 | 4.4% [1.2 to 7.6] | 25.5% [19.0 to 32.2] | 61.9% [53.9 to 69.7] | 55.9% [48.1 to 63.4] | 49.5% [42.3 to 57.1] | 60.7% [53.4 to 68.1] |
| Brand or variant, in the 50 | 4.4% [1.2 to 7.6] | 28.1% [21.2 to 34.9] | 94.6% [90.6 to 97.8] | 90.5% [85.5 to 94.9] | 91.9% [86.8 to 96.0] | 95.5% [91.9 to 98.6] |
| English, first 1 | 0.0% [0.0 to 0.0] | 0.0% [0.0 to 0.0] | 0.0% [0.0 to 0.0] | 1.8% [0.0 to 4.1] | 3.5% [1.1 to 6.4] | 0.0% [0.0 to 0.0] |
| English, first 3 | 0.0% [0.0 to 0.0] | 0.0% [0.0 to 0.0] | 0.6% [0.0 to 1.7] | 5.0% [1.8 to 8.5] | 8.8% [4.7 to 13.1] | 1.7% [0.0 to 4.1] |
| English, in the 50 | 0.0% [0.0 to 0.0] | 0.0% [0.0 to 0.0] | 3.1% [0.6 to 6.0] | 19.6% [13.2 to 25.9] | 27.9% [21.0 to 34.6] | 23.6% [17.0 to 29.8] |

## The comparisons

Five pairs were fixed before the run: L against T, S against T, L against S, and H against each of its halves. For each pair and shopper style, the table counts the searches only one of the two found in the first 10. Those counts are of searches, unweighted; the gap is between the band-weighted shares above.

A difference is stated only where the gap is over 8 points **and** an exact two-sided sign test on those searches gives p under 0.05. The test alone, run fifteen times, would give about one false alarm.

| Pair | Style | Only the first | Only the second | Gap (points) | p | Verdict |
|---|---|---|---|---|---|---|
| L against T | Everyday | 10 | 19 | -6.5 | 0.1360 | No difference shown |
| L against T | Brand or variant | 7 | 15 | -5.4 | 0.1338 | No difference shown |
| L against T | English | 24 | 0 | +15.1 | < 0.0001 | **L ahead** |
| S against T | Everyday | 15 | 18 | -2.0 | 0.7283 | No difference shown |
| S against T | Brand or variant | 7 | 19 | -7.5 | 0.0290 | No difference shown |
| S against T | English | 9 | 0 | +5.6 | 0.0039 | No difference shown |
| L against S | Everyday | 8 | 14 | -4.5 | 0.2863 | No difference shown |
| L against S | Brand or variant | 11 | 7 | +2.1 | 0.4807 | No difference shown |
| L against S | English | 19 | 4 | +9.5 | 0.0026 | **L ahead** |
| H against T | Everyday | 6 | 10 | -3.0 | 0.4545 | No difference shown |
| H against T | Brand or variant | 9 | 1 | +5.4 | 0.0215 | No difference shown |
| H against T | English | 12 | 0 | +7.6 | 0.0005 | No difference shown |
| H against L | Everyday | 10 | 5 | +3.5 | 0.3018 | No difference shown |
| H against L | Brand or variant | 17 | 1 | +10.9 | 0.0001 | **H ahead** |
| H against L | English | 0 | 12 | -7.5 | 0.0005 | No difference shown |

Five rows have p under 0.05 but a gap of 8 points or less, so they read "no difference shown". Other chains' wording is not tested (see "What these numbers may and may not claim"); there, the pairs differ on at most one search each.

## What was expected, and what came out

The design wrote these expectations before the run:

- **"English: both models far above T and B (B finds 0 of 150)."** Only L. It found 16.8% against T's 1.7%, a stated difference against T; B, at 0%, is not one of the tested pairs. S found 7.3%, 5.6 points above T: under the bar, so no difference is shown. Even L left 123 of the 150 English searches outside the first 10.
- **"Everyday Hebrew: the models ahead of T, by an unknown margin."** Not seen. T 33.5%, S 31.6%, L 27.1%; no difference shown.
- **"Brand or variant: no gap, or T ahead."** No difference shown. T 77.4%, S 69.9%, L 72.0%.
- **"L against S: ... here probably inside the noise, unless in English."** As expected. L was ahead in English (+9.5 points), with no difference shown in the Hebrew styles.
- **"H against its better half: probably inside the noise."** As expected.
  - T is the better half in both Hebrew styles; H against T was -3.0 and +5.4.
  - L is the better half in English; H against L was -7.5, with p 0.0005, just under the 8-point bar.
  - In brand or variant, where L is the weaker half, H was ahead of L.

## Did the writer echo the names?

The model that wrote the shopper-style searches was shown each product's published names, and told never to copy one. This check was added after the results were read; the design did not have it. It measures how much of each search still matches those names (`peek.py`). Text is normalised as the site's search does it. "Pieces" are T's three-letter pieces; a whole word has two characters or more. Beside each figure is the same measure against one other product of the same band, drawn at random for each search (seed `q61-peek`).

| Style | Searches | Pieces found in its product's names (mean; median) | The same, a drawn product | Shares a whole word with its product's names | The same, a drawn product |
|---|---|---|---|---|---|
| Other chains (reference) | 495 | 100.0%; 100.0% | 3.1%; 0.0% | 100.0% | 3.4% |
| Everyday | 150 | 73.9%; 85.7% | 3.1%; 0.0% | 81.3% | 1.3% |
| Brand or variant | 150 | 73.3%; 75.0% | 2.4%; 0.0% | 94.0% | 2.7% |
| English | 150 | 0.9%; 0.0% | 0.0%; 0.0% | 2.7% | 0.0% |

Found in the first 10, by whether the search shares a whole word with its product's names (counts of searches, unweighted):

| Style | Shares a word: searches; T; L | Shares none: searches; T; L |
|---|---|---|
| Everyday | 122; 47; 39 | 28; 4; 3 |
| Brand or variant | 141; 115; 109 | 9; 4; 2 |
| English | 4; 3; 3 | 146; 0; 24 |

How to read these figures (the rule was written into `peek.py` before it ran): they are descriptions, and no score is adjusted by them. The drawn product shows only how much overlap chance gives; any search aimed at its product, a shopper's too, would beat it. Both T and the large model find far more of the searches that share a word than of those that share none, so the figures do not show the echo helping one more than the other. A real shopper may also reuse a published name's words, so these searches cannot separate the writer's echoing from ordinary wording. Only real shoppers' searches could.

## Misses

The counts below are of searches whose product was not in the first 10. They are unweighted; the percentages elsewhere weigh the three shopper styles by band.

| Arm | All | Other chains | Everyday | Brand or variant | English |
|---|---|---|---|---|---|
| A | 610 | 201 | 116 | 143 | 150 |
| B | 370 | 4 | 110 | 106 | 150 |
| T | 281 | 4 | 99 | 31 | 147 |
| S | 288 | 5 | 102 | 43 | 138 |
| L | 274 | 4 | 108 | 39 | 123 |
| H | 265 | 4 | 103 | 23 | 135 |

Six examples of the failures seen. "Place" for A and B is the product's place in their list of 50; for T, S, L and H it is its place among all products. Every miss is in the results file:
- for T, S and L, with the product's best-matching name and the first product shown;
- for H, with the product's place and best name in each half;
- for A and B, with the scorer's cause.

1. **A broad search.** "נוזל רצפות" (everyday: "floor cleaner"), for "נוזל רצפות כחול 4ל LU" ("floor cleaner, blue, 4 l, LU"). Dozens of floor cleaners fit the search, and nothing in it points to this one. Places: A 13, B 11, T 39, S 34, L 40, H 41.
2. **The meaning is not in the name.** "בקבוק לתינוק" (everyday: "baby bottle"), for "בקבוק 360מל סוויטי" ("bottle 360 ml, Sweety"). The name never says "baby". Both models put another baby bottle first: "בקבוק אנטי קוליק 260 מ"ל" ("anti-colic bottle 260 ml"). A and B: not in their 50; T 228, S 643, L 478, H 263.
3. **Two words for one thing.** "שזיף בלי חרצן" (brand or variant: "plum without a pit", with חרצן for pit), for "שזיפים ללא גלעין 330 גרם" ("pitted plums 330 g", with גלעין for pit). T put frozen pitted cherries first, matching the word חרצן; L put a dried pitted plum first. A and B: not in their 50; T 36, S 152, L 49, H 12.
4. **Another product fits the search as well.** "שקיות זיפ לוק" (brand or variant: "zip lock bags"), for "20 שקיות זיפר להקפאה" ("20 zipper freezer bags"). L's first product was "זיפלוק שקיות איחסון" ("Ziploc storage bags"). A and B: not in their 50; T 19, S 24, L 99, H 31.
5. **English against a Hebrew name.** "durum lasagna", for "האופה לזניה מחיטת דו" ("HaOfe lasagna of du[rum] wheat"; the published name stops at 20 characters, on "דו"). T shares no three-letter piece with the name, so it does not list the product. S 20,209, L 261, H 293.
6. **The blend losing what one half found.** "angus burgers", for "המבורגר אנגוס500ג קרלוס" ("Angus hamburger 500 g, Carlos"). L found it at place 4. T did not list it, so its H score came from L alone, 1/(60 + 4), and eleven products came before it: place 12, a miss.

## The model step: where it ran, and how it was measured

**Pins.** The model step ran in its own environment:
- Python 3.13: 3.13.18 on the Mac, 3.13.17 on the Windows laptop.
- sentence-transformers 6.2.0, torch 2.15.0 (the CPU build on the Windows laptop), transformers 5.22.1, numpy 2.5.4 and pyarrow 26.0.1, resolved from packages uploaded before 4 November 2026, a month before the run.
- Every dependency pinned in `experiments/embed/requirements.txt`; the Windows laptop's `requirements-win.txt` adds colorama 0.4.6.
- The models at revisions `614241f622f5` (small) and `3d7cfbdacd47` (large). Each file was checked against the model hub's hash when fetched, then loaded offline.

The loader, the arms, the search and the scoring ran in the project's own environment, on DuckDB 1.5.6. MB below are 10^6 bytes; MiB are 2^20 bytes.

**What happened, in order.**

1. **On the Mac** (8 GB of memory), the first step embedded 1,000 names for each model, alone. A browser, an editor and a virtual machine were open at the time; the design asks for them closed. Before the large model's run, 11,066 of the Mac's 12,288 MiB of swap were already in use.
   - The small model fit the design's rule: its full run projected at 299 s, and its footprint was 752 MB.
   - The large model did not. Its first step took 627 s, 585 s of it encoding, with 2,396,125 page faults, and its full run projected at about 448 minutes, against the rule's 90.
2. **The design's answer** to a large model that does not fit is the base model (`multilingual-e5-base`) in its place. The owner chose instead to move the model step to a larger machine: a Windows 11 laptop with 16 logical processors and 32,928,129,024 bytes of memory.
3. **On the Windows laptop**, both first steps ran under the design's 3,500 MB memory bar.
   - The small model fit, and its full run followed.
   - The large model's 4,088 MB was over the bar, so its full run did not start. The run's summary says "does not fit: memory 4,088 MB, over 3,500 MB".
4. **The owner then set the Windows laptop's bar at 16,000 MB**, about half its memory, keeping the time bar and the limit (the projection plus half). The large model's full run was started on its own, and finished inside both.

The search, the scoring, the speed-index extra and the echo check all ran on the Mac.

**The first step** (1,000 names):

| | Small, Mac | Large, Mac | Small, Windows laptop | Large, Windows laptop |
|---|---|---|---|---|
| Wall time (Mac: `/usr/bin/time`; Windows laptop: the script's own) | 52.07 s | 627.42 s | 29.32 s | 61.11 s |
| Wall time, by the Windows laptop's driver | | | 30.9 s | 62.8 s |
| Encoding 1,000 names (the script's own, on both) | 5.52 s | 585.46 s | 3.61 s | 44.54 s |
| Memory | footprint 752 MB | footprint 759 MB | peak private 2,293 MB | peak private 4,088 MB |
| Threads | 4 | 4 | 8 | 8 |

The two memory rows do not use the same measure.
- The Mac's figure is macOS's peak memory footprint, which leaves out the memory-mapped weights file (0.47 GB for the small model, 2.24 GB for the large).
- The Windows laptop's figure is the process's peak private bytes, read by the script. Private bytes grew by 854 MB while the small model loaded (its weights: 471 MB) and by 2,631 MB for the large (2,240 MB). So the weights are taken to have been copied into private memory, and are counted once.

**The full runs** (Windows laptop; 44,878 names and 942 search texts):

| | Small | Large |
|---|---|---|
| Projected from the first step | 191.1 s | 2,057.4 s |
| Limit | 286.7 s | 3,086.1 s |
| Wall time, the script's own | 172.06 s | 1,198.53 s |
| Wall time, by the driver | 173.5 s | 1,199.8 s |
| Names; search texts | 153.29 s; 2.85 s | 1,156.85 s; 22.56 s |
| Peak private memory | 2,754 MB | 5,022 MB |
| Peak working set | 1,670 MB | 3,862 MB |

The large model's full run took 58% of its projection: its first 1,000 names took 44.5 ms each, the full run 25.8 ms a name.

How the times were measured:
- The script's own time runs from before its heavy imports, so it leaves out the interpreter's start and exit.
- The driver timed the same run from outside, start and exit included.

On the Mac, scoring and ranking every name for one search with the large model's vectors took a median 140 ms; the 95th percentile was 157 ms. This was measured in the extra's run, below.

## The speed-index extra: HNSW (approximate search)

This is separate from everything above: no arm uses it, and no figure above depends on it.

**Setup.** DuckDB's `vss` extension built an HNSW index over the large model's 44,878 name vectors.
- Version `b833341`, for DuckDB 1.5.6 on macOS arm64. Its file was last modified on 27 September 2026, more than a month before the run.
- The extension's default settings, with the cosine metric.
- Built on the Mac (8 threads), twice in one run, the second time after dropping the first. The builds took 20.7 s and 17.0 s, and DuckDB put each index at about 290 MB.

For each of the 942 distinct search texts, the index's ten names were compared with the exact ten nearest names that numpy computed in the model step.

**Recall at 10:** the first build returned 94.2% of the exact ten names, the second 93.9%. The two builds gave a different ten for 78 of the 942 texts. Why the two builds differ was not looked into.

| Exact names returned | 10 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 | 0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Searches, first build | 686 | 138 | 49 | 28 | 15 | 8 | 10 | 2 | 3 | 0 | 3 |
| Searches, second build | 675 | 141 | 57 | 26 | 11 | 15 | 8 | 2 | 4 | 2 | 1 |

In each build, five of the returned names outside the exact ten tie with DuckDB's own exact tenth, to within 0.000001.

Searches with none of their exact ten:
- In the first build: "\*מבצע\* עגבניות חתוכו" ("\*sale\* chopped tomatoes", cut off), "\*מבצע\* פסטרמה ברביקי" ("\*sale\* barbecue pastrami") and "תבנית אלומיניום חד פעמית" ("disposable aluminium baking tin").
- In the second build: only the first of these.

**Time per search on the Mac.** The search's vector was held inside DuckDB for every timed statement, so no time below includes passing a 1,024-number vector in from Python. Setting it took a median 1.8 ms, not included below.

| Statement | Median | 95th percentile |
|---|---|---|
| The index, first build | 4.3 ms | 9.2 ms |
| The index, second build | 2.1 ms | 2.9 ms |
| The same ten-name statement on a copy without the index | 103.7 ms | 115.6 ms |
| Every name scored, ranked and returned (the arms' statement, with the vector read from a variable) | 140.0 ms | 157.0 ms |

In the first build's pass, each index search ran right after the previous search's two full scans; in the second build's pass, the index statement ran alone. The build and the order changed together, so these figures cannot say why the second pass was faster. They are for DuckDB's `vss` on this Mac, at this size, and say nothing about HNSW in general.

## Departures from the design

- **The model step moved to a Windows laptop.** Under the design's rule the large model did not fit on the Mac. The design's fallback, the base model, was not taken; the model step moved instead, and the owner set a 16,000 MB memory bar there (see "What happened, in order").
- **Heavy apps were open during the Mac's first step.** The design asks for them closed.
- **Memory on the Windows laptop** is peak private bytes, not the design's footprint.
- **Text left the Mac.** The design says no text leaves the Mac. The 44,878 names, the 942 tuning search texts and the 1,000 first-step names were copied to the Windows laptop. The frozen test-search file did not go, so no held-out search went with them, and nothing was sent to an online service.
- **Row A's code** is commit 7ff9faf's `src/`, unpacked with `git archive`; its `search.js` matches that commit's byte for byte. The project's scorer design ([product-names.md](product-names.md), section 8) runs row A from a checkout of the commit instead.
- **One DuckDB statement per search**, each scoring every name (942 per model), to bound memory. This changes how the work is split, not what is computed.
- **H fuses each half's full ranking**, not its list of 50: every product T scores (all that share a piece) and every product L scores.
- **H's best-matching name.** H fuses places, not names' scores, so it has no best-matching name of its own. Its misses give the product's place and best name in T and in L instead.
- **The HNSW metric**, cosine, is the one setting given: it names the question the exact search answers. Every other setting is the extension's default.
- **The echo check** (`peek.py`) was added after the results were read. The design did not have it.

## Checks

The project usually guards code with planted bugs: deliberate breaks that its tests must catch. This code runs once, so the design puts five checks in their place:

1. **The known is reproduced.** Rows A and B, run through the project's search scorer's own functions, equal the scoring it recorded on 4 December 2026. That holds in all 34 cells of each row and in every search's place.
2. **Two engines agree.** For each model, DuckDB's ten nearest names match numpy's for 942 of 942 search texts, under the design's allowance.
   - The allowance: a place may hold a different name where the two names' cosines are closer than 0.000001.
   - At least two of the large model's tens differ from numpy's in their tenth name this way.
   - The largest gap between the two engines' cosines for one of numpy's ten names was 0.0000008 for the small model and 0.0000020 for the large. The allowance applies only where the two tens put different names at a place.
3. **A known answer.** Every other-chain search is a published name of its own product, so in T that product must share the top score. It does, for 495 of 495.
4. **Small tests on made-up data:**
   - the loader drops a held-out entry;
   - T's score on a worked example;
   - the fusion and the best-name rule;
   - two for the Windows laptop's memory readers and its stop rule.

   All pass.
5. **A fresh review** of the code and a draft of this write-up against the results files. Its findings are folded in here: the speed-index times were re-measured and the index built twice. The echo check was added in the same round, from a question raised after the results were read. A second, narrower review checked the fixes.

## What these numbers may and may not claim

Always said with the numbers:

- **The size:** 25,229 products and 44,878 distinct names.
- **The half:** these are tuning-half numbers. Nothing was tuned on them, but they are not the held-out score. An arm picked after reading this table, T or H for instance, is flattered by the pick.
- **Who wrote the searches:** the 450 shopper-style searches were written by a model, Grok 4.7 in Cursor, not by shoppers. It pulled two ways:
  - It was told "Never copy a listed name, whole or as it is written", which favours an arm that matches meaning over one that matches letters.
  - It was also shown the names, which can leave their letters in its searches; that would favour letter matching. 81.3% of everyday and 94.0% of brand-or-variant searches share a whole word with their product's names, but these searches cannot tell echoing from ordinary wording, and the figures do not show it helping T more than the large model (see "Did the writer echo the names?").

  Which pull is stronger is not known.
- **The noise:** about 8 points either way per style, at 150 searches.
- **Other chains' wording:** those 495 searches are names copied from the registry, so T, S and L hold the answer's own text among what they search. 119 of the 495 are the published name of more than one product, and 5 of more than ten. That style checks the code; it claims nothing.

Not claimed:
- That embedding search finds products better than word matching on these searches. No model was shown ahead of the letter-piece control in either Hebrew style; L was, in English only.
- Anything about the models' Hebrew beyond these searches.

Nothing here changes the site. A model search would have to embed each search as it is typed, and the site, a set of static files, does not do that.

## Files

**Code:** `experiments/embed/`, labelled throwaway. The figures come from the code at commit 67e1190. The one exception is the Mac's first step, which ran `model_step.py` as of commit 7672be5, whose encoding is the same.
- `loader.py`: the only code that opens the frozen test searches; it keeps the tuning half.
- `model_step.py`, `run_windows.py` and `measure.py`: the model step.
- `arms.py`: the arms, the scoring, the checks and the report.
- `hnsw.py`: the speed-index extra.
- `peek.py`: the echo check.
- `test_embed.py`: the small tests.

**Results** (not in git), under `data/embed/`:
- `results.json`: every cell, pair and miss.
- `arm-*.json` and `check-*.json`.
- `first-*.json`, `full-*.json` and `summary.json`: the model step's figures.
- `hnsw-large.json`: the speed-index extra.
- `peek.json`: the echo check.
