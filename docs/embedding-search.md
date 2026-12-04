# Embedding search against word matching: a throwaway comparison (design)

**Grade: throwaway** (the owner's, 2026-12-02). One measurement, run by hand on the Mac with local models, for $0. Nothing here reaches the site, the morning build, AWS or the public scorecard. The project's rules on pins, package age, the held-out half and a fresh review hold in full; its rule on tests and planted bugs is met another way (section 8, question 1).

**Status:** 2026-12-04 (q61): both questions answered by the owner that day (at the end); built and run that day; the results, and the departures from this design, are in [embedding-search-results.md](embedding-search-results.md). Every figure was read that day from the repository's data, the models' own pages or PyPI ("Sources"); anything not checked is marked UNVERIFIED. No separate plan: section 6 is the build order.

## The goal

Measure, on this project's own names and test searches, whether embedding search finds a grocery product from a shopper's typed search better than the site's word matching, so that the owner can state vector-search experience with measured numbers. The result feeds a later release's shopping-list matcher, not the current release's scorecard ([product-names.md](product-names.md), section 8).

## 1. The data

- **What is searched:** the registry of 23 November 2026, the day the test searches were frozen on: 25,229 products, 44,878 distinct published names (20 characters on average, 39 at most).
- **The searches:** the tuning half of the frozen test searches ([product-names.md](product-names.md), section 7): 945 searches for 400 products. Other chains' wording, 495; everyday Hebrew, brand or variant, and English, 150 each.
- **The held-out half is never read.** One loader opens the freeze: it checks the file's SHA-256 against the committed one, keeps the entries whose `half` is `tuning`, drops the rest before any text is used, and stops unless 945 remain. No command takes a half, and the model step reads only the 942 distinct tuning texts the loader wrote.

## 2. The arms

Every arm answers a search with at most 50 products, each once, best first, as the site's list does. In T, S, L and H a product scores as its best name does, and ties end in barcode order.

| Arm | How it ranks |
|---|---|
| **A**, today's search | The scorer's `row_a` (commit 7ff9faf's own `search.js`): the products one of whose names holds the text, in name order. A list, not a ranking. |
| **B**, the word index | The scorer's `row_b`: A's list, then the products where every search word starts a token of a name, in the word index's seven steps. |
| **T**, character trigrams: the control | No model. A name or a search is normalised as the site does (`shopper.search.normalize`), given a space at each end and cut into its set of three-character pieces. A piece weighs ln(N / the names holding it), N the 44,537 distinct normalised names. The score is the cosine of the two weighted sets; a product sharing no piece is not listed. |
| **S**, the small model | `intfloat/multilingual-e5-small`. Each distinct name is embedded once, as published, after the prefix `passage: `; each search as typed, after `query: `, as the model's card requires [S1]. The score is the cosine of the two vectors, against every name: exact search. |
| **L**, the large model | `intfloat/multilingual-e5-large`, the same way. |
| **H**, the hybrid | Reciprocal rank fusion of T and L: a product scores 1/(60 + its place in T) + 1/(60 + its place in L), an arm that does not list it adding nothing. The 60 is the paper's [S4]. |

**Why T.** In the two Hebrew shopper styles, 176 of B's 216 misses have one cause: a word of the search starts no token of the product. Part of that is meaning and part is spelling or word form, which pieces of words catch with no model. Without T, "semantic search" would take the credit for both, so the models are judged against T.

**Why H fuses T and L.** T knows no meaning and no English; a model can blur sizes and near-identical variants. Arms that fail differently are where fusion can beat both. B would be a poor half: in 338 of its 370 misses it does not list the product at all. L is fixed now, before any score.

Nothing is tuned: the prefixes are the card's, the 60 is the paper's, and no setting is tried at a second value.

## 3. The two models

| | S: multilingual-e5-small | L: multilingual-e5-large |
|---|---|---|
| Parameters | 117,654,272 | 559,890,946 |
| Layers; numbers in a vector | 12; 384 | 24; 1,024 |
| Weights (`model.safetensors`) | 0.47 GB | 2.24 GB |
| Licence; published; last changed | MIT; 30 June 2023; 2 April 2026 | MIT; 30 June 2023; 2 April 2026 |
| Revision pinned | `614241f622f5` | `3d7cfbdacd47` |

Both need no account, list Hebrew among 100 languages, and come from one family trained the same way [S1] [S2] [S3], so a gap between them reads as size. The card's Mr. TyDi table (eleven languages, none Hebrew) averages 64.4 for small, 65.9 for base and 70.5 for large. How good either is on Hebrew product names is UNVERIFIED: this measurement is the check, for this task only. Not picked: `BAAI/bge-m3` (MIT, 2.27 GB): beside S it would change size and training at once, and its PyTorch weights come only as a pickle file [S2].

**Expected, written before the run,** at about 8 points of noise either way a style:

- English: both models far above T and B (B finds 0 of 150). The one gap sure to show.
- Everyday Hebrew: the models ahead of T, by an unknown margin. Brand or variant: no gap, or T ahead.
- L against S: about 6 points apart on the card's table, on another task; here probably inside the noise, unless in English. If no gap shows, the finding is that the small model was enough.
- H against its better half: probably inside the noise.

## 4. Two environments

- **The model step** runs in its own environment, `.venv-embed` (Python 3.13), and imports nothing from the project. Every package is pinned exactly, the project's way: `pip install --uploaded-prior-to=<the run's day less one month> sentence-transformers==6.2.0 torch==2.15.0 transformers==5.22.1 numpy==2.5.4 pyarrow==26.0.1`, the resolved tree frozen into a requirements file and installed from it with `--no-deps --only-binary=:all:`, then `pip check`. Each of the five is the newest on PyPI older than a month on 4 December 2026, with a wheel for Python 3.13 on macOS arm64 [S5]; torch's needs macOS 14, which this Mac runs.
- **The models** are fetched once, at the revisions above: the weights, tokenizer and config files only, 2.75 GB for the two. After that every run loads with `local_files_only=True`, and `trust_remote_code` stays off. No text leaves the Mac.
- **Everything else** (the loader, arms A, B and T, the search, the fusion, the scoring) runs in the project's own `.venv`, on its DuckDB 1.5.6 and the scorer's own code.
- **The search is DuckDB's.** Each model's vectors, written by the model step as a Parquet file, are loaded into a table with a `FLOAT[384]` or `FLOAT[1024]` column, and one statement takes `array_cosine_similarity` between each search and every name. No index, no pgvector, no HNSW: 44,878 names are few enough for exact search (L's vectors are 184 MB), and an approximate index would add misses of its own.

## 5. The first step, and its stop rule

Before any full run, each model embeds the same 1,000 names, alone, in a fresh process, under the heavy-run lock (one heavy run at a time on this Mac), on the CPU, with the browser and other heavy apps closed. `/usr/bin/time -l` gives the wall time and the peak memory footprint.

A model **fits** when its peak memory footprint is at most 3,500 MB, nothing stopped the process, and its full run (44,878 names, 942 searches), projected from the 1,000, is at most 90 minutes. The full run's limit under the lock is that projection plus half.

- S does not fit: stop, and report to the owner.
- L does not fit: `intfloat/multilingual-e5-base` (278,044,162 parameters, 768 numbers, 1.11 GB, MIT, the same family) takes its place, in H too, after the same first step. The card puts base 1.5 points above small, so that pair is not expected to differ: the second model is then a repeat, not a comparison, and the write-up says so. If base does not fit either, one model runs.
- A run stopped for low memory counts as not fitting, and is not restarted.
- Disk: stop before the install with under 6 GB free. The experiment needs about 4 GB (models 2.75, vectors 0.25, the environment about 1, UNVERIFIED), and macOS's swap files share the disk.

## 6. The run, in order

1. The environment, the models, the first step.
2. The loader writes the names and the tuning texts for the model step.
3. Rows A and B, run through the scorer's own functions, must equal the tuning-half scoring recorded on 4 December 2026 (`010926Z-score-81f0`) in all 34 cells of each row. Any difference stops the run.
4. T is scored.
5. S, then L: the full embedding, one at a time, each under the heavy-run lock. Later steps read the stored vectors, so the table can be rebuilt without the model.
6. The search, the fusion, the scoring, section 8's checks, the report.
7. The speed-index extra (question 2), last, and only if DuckDB's `vss` extension for 1.5.6 passes the one-month rule: built on L's stored vectors, reported under its own heading, used by no arm. If the extension fails the rule, the extra is dropped, the write-up claims nothing about approximate search, and the comparison is unaffected.
8. A fresh reviewer, who has not seen the work, reads the code and the draft write-up against the results file. The write-up is then committed, and pushed on the owner's go. The models are deleted on the owner's word.

## 7. Output

**The table.** For each arm and style: found in the first 1, the first 3, the first 10, and anywhere in the 50. The first 10 and the 50 come from the scorer's `table()` unchanged. It gives the first 1 and 3 for English only, so for the other styles the script calls the scorer's own `_groups` and `_cell` at depths 1 and 3. Every figure is then the scorer's: the three shopper styles weighted by band, an interval from 2,000 resamples of products. Nothing under `offline/names/` is edited. Known already, from the recorded scoring:

| Found in the first 10 | Other chains (495) | Everyday (150) | Brand or variant (150) | English (150) |
|---|---|---|---|---|
| A, today's search | 59.4% | 21.9% | 4.4% | 0% |
| B, the word index | 99.2% | 26.1% | 28.1% | 0% |
| T, S, L, H | to be measured | | | |

**Pairs.** For L against T, S against T, L against S, and H against each of its halves: the searches only one of the two found, by shopper style. A difference is stated only where the first-10 gap is over 8 points and an exact two-sided sign test on those searches gives p under 0.05; the test alone, run fifteen times, would give about one false alarm. Anything less is "no difference shown".

**Misses.** For each arm, every search whose product is not in the first 10, printed: its id and text, the product's place among all products (T, S, L and H rank past the 50), its best-matching name, and the first product shown. Rows A and B keep the scorer's causes.

## 8. What is written, and how a wrong number is caught

- **In git:** this design, as `docs/embedding-search.md`; after the review, the write-up, `docs/embedding-search-results.md`: the pins, the first step's figures, the tables, the pairs, example misses, section 3's expectations beside what came out, section 9's limits.
- **In git, labelled throwaway** (question 1: the owner's (a)): the code and its pins, `experiments/embed/`.
- **Never in git:** `.venv-embed/` (one new `.gitignore` line, as `.venv-dbt` has); the models, the vectors and the results file with every miss, under `data/embed/` (`data/` is ignored already). Nothing is put in the archive.

**The rule on tests and planted bugs, argued.** "Tests for every component and a mutation for every rule" guards code that keeps running against its next change. This code runs once and its only product is a table, so the guards aim at a wrong table:

1. *The known is reproduced* (step 3): it proves the half's selection and the scoring path.
2. *Two engines agree:* the model step also writes the ten nearest names of every search from a plain numpy product. DuckDB's ten must match, but for swaps between cosines closer than 0.000001.
3. *A known answer:* every other-chain search is a published name of its own product (495 of 495, checked), so in T that product must share the top score.
4. *Three small tests,* by hand on made-up data: the loader drops a held-out entry; T's score on a worked example; the fusion and the best-name rule.
5. *The fresh review* of step 8.

Not done: planted bugs, CI, the coverage floor; CI would need torch and a model to run code that runs once. The owner chose this on 2026-12-04 (question 1, (a)): for this code only, the five guards stand in for planted bugs, and `experiments/` is outside the packages the coverage floor measures.

## 9. What the numbers may and may not claim

**May:** that on 945 test searches over 25,229 products, exact cosine search over a named model's embeddings found the product in the first 1, 3 or 10 for a stated share of each style, beside today's search, the word index and a trigram control; that a hybrid by reciprocal rank fusion was measured beside both its halves; each model's time and memory on an 8 GB laptop.

**Always said with the number:**

- *The size:* 25,229 products and 44,878 distinct names, never the items table's larger count.
- *The half:* tuning-half numbers. Nothing was tuned on them, but they are not the held-out score, and an arm picked after reading them is flattered by the pick.
- *Who wrote the searches:* the 450 shopper-style searches were written by a model (Grok 4.7, in Cursor) told "Never copy a listed name, whole or as it is written", which favours an arm that matches meaning over one that matches letters. They are not shoppers' searches.
- *The noise:* about 8 points either way a style at 150 searches.
- *Other chains' wording:* those 495 searches are names copied from the registry, so T, S and L hold the answer's own text in what they search (119 of the 495 searches, 116 of their distinct texts, name more than one product; 5 more than ten). The style checks the code and claims nothing.

**Never:** "production", "deployed" or "serves shoppers": nothing ships, and a search must be embedded when it is typed, which a static site cannot do. "Semantic search beats keyword search", unless a model beats T and not only A or B. "RAG": nothing is generated; this is retrieval. A vector database, an index or approximate search, unless question 2's extra runs, and then only its own labelled figure. Anything about the models' Hebrew in general.

## 10. What it does not do

It changes no page, nor `search.js`, the word index, the scorer or the product-names plan. It reads no held-out search, calls no paid API, needs no key or account, touches no AWS resource and runs on no schedule. It trains nothing, tries no quantised build of a model, adds no reranker and no query rewriting, and tries no second registry day. An embedding row on the public scorecard would be other work: production grade, frozen by commit before the held-out half is scored, with [product-names.md](product-names.md) section 8 amended.

## 11. Cost

$0 a month: nothing is scheduled, hosted or billed. One time: $0, about 3 GB of downloads, and about 8 to 10 hours (estimate): the environment and the first step 2, the code and its checks 4, the runs 1 to 2 (mostly waiting), the review and the write-up 2; about 2 more if the speed-index extra runs.

## Questions for the owner, answered 2026-12-04

1. **Is the code public, and at what grade?** *The owner's answer: (a).* (a) *Recommended:* committed under `experiments/embed/`, labelled throwaway, with section 8's five guards in place of planted bugs; a reader of the write-up can then rerun its numbers. (b) Kept outside the repository, as the project's earlier throwaway measurements were: the rule does not arise, and the write-up says its code is not published. (c) Committed at the project's grade: the loader, T, the fusion and the best-name rule become tested code with planted bugs, in CI, and the model step stays a script; about 5 hours more (estimate).
2. **The optional extra: an HNSW recall test?** *The owner's answer: yes, as the last step (section 6, step 7), and only if the extension passes the one-month rule; otherwise it is dropped.* *Yes:* L's vectors in an in-memory DuckDB table, an HNSW index from DuckDB's `vss` extension at its defaults (experimental, its documentation says [S6]), and for the 942 searches the share of the exact ten nearest names that the index returns, with the time of each; reported under its own heading, used by no arm. About 2 hours more, and one more download, the extension, which must first be shown to pass the one-month rule (UNVERIFIED that it can be). *No:* nothing about approximate search is claimed.

**Calls (the owner can overturn any):** the pair of models, and base as the fallback; DuckDB's function as the search, numpy as its check; T's exact form; H's two halves and its 60; names embedded as published, searches as typed; the stop rule's 3,500 MB, 90 minutes and 6 GB; no separate plan; example misses in the write-up, every miss in the local results file; the files' names.

## Sources

Read on 2026-12-04.

- [S1] `huggingface.co/intfloat/multilingual-e5-small`: the card, and the Hub's records (`/api/models/…`, `…/tree/main`).
- [S2] The same for `intfloat/multilingual-e5-large`, `intfloat/multilingual-e5-base` and `BAAI/bge-m3`.
- [S3] Wang and others, "Multilingual E5 Text Embeddings: A Technical Report", arXiv:2402.05672.
- [S4] Cormack, Clarke and Büttcher, "Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods" (2009), `cormack.uwaterloo.ca/cormacksigir09-rrf.pdf`.
- [S5] PyPI's JSON for each package: versions, upload days, wheels.
- [S6] `duckdb.org/docs/1.5/core_extensions/vss.html`.
- On the Mac, read-only: the registry's and the tuning half's counts; rows A and B from the scoring `010926Z-score-81f0`; `array_cosine_similarity`, a `FLOAT[n]` column and a Parquet list cast to it, tried on the project's DuckDB 1.5.6 with a three-row made-up table.
