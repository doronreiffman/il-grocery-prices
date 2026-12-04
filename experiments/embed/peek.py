"""Throwaway (docs/embedding-search.md, grade: throwaway). A check the design did not have (the review's E11): does the
model that wrote the shopper-style searches echo the store names it was shown? The writer was given each product's
barcode and distinct published names (offline/names/searches.py, `grok_files`) and told never to copy a listed name.

    PYTHONPATH=src:offline .venv/bin/python experiments/embed/peek.py <data>

Only the tuning half, through loader.py. Text is normalised as the site's search does (`shopper.search.normalize`), as
T does. For each shopper style, and for other chains' wording as a reference (those searches are published names):
  (a) pieces: the share of a search's three-character pieces (T's `pieces3`, padded the same way) found among its own
      product's names' pieces, averaged over the style's searches; beside it, the same share against one other product
      drawn at random per search from the registry's products in the same band (seed SEED, each draw recorded);
  (b) words: the share of searches with at least one whole word (two characters or more, after normalising) that is
      also a word of one of its product's names; beside it, the same against the drawn product;
  (c) within each style, T's and L's found-in-the-first-10 counts (unweighted) for the searches that share such a word
      with their product's names and for those that do not.

The reading rule, written before the first run: the figures are described, and no score is adjusted by them. A real
shopper may also reuse a store name's words, so these searches cannot separate the writer's peeking from ordinary
wording; only real shoppers' searches could. The write-up says so beside the figures.

Writes <data>/embed/peek.json and prints a summary.
"""
import json
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

from arms import pieces3
from loader import load
from names.score import FIRST
from names.searches import STYLES, band
from shopper.search import normalize

SEED = "q61-peek"
MIN_WORD = 2


def words(text: str) -> set[str]:
    """A text's words of MIN_WORD characters or more, once normalised."""
    return {word for word in normalize(text).split(" ") if len(word) >= MIN_WORD}


def piece_share(text: str, held: set[str]) -> float:
    """The share of the text's pieces found in `held`."""
    found = pieces3(normalize(text))
    return sum(piece in held for piece in found) / len(found)


def main(data: Path) -> None:
    half, covered = load(data)
    out = data / "embed"
    pieces_of, words_of, pool = {}, {}, defaultdict(list)
    for code in sorted(covered):
        item = covered[code]
        names = set(item.names.values())
        pieces_of[code] = set().union(*(pieces3(normalize(name)) for name in names))
        words_of[code] = set().union(*(words(name) for name in names))
        pool[band(item)].append(code)
    rng = random.Random(SEED)
    drawn = {}
    for search in half.searches:
        other = search.barcode
        while other == search.barcode:
            other = rng.choice(pool[search.band])
        drawn[search.id] = other
    found10 = {arm: {text: record["list"][:FIRST] for text, record in
                     json.loads((out / f"arm-{arm}.json").read_text(encoding="utf-8")).items()} for arm in ("T", "L")}
    styles = {}
    for style in STYLES:
        chosen = [search for search in half.searches if search.style == style]
        own = [piece_share(search.text, pieces_of[search.barcode]) for search in chosen]
        other = [piece_share(search.text, pieces_of[drawn[search.id]]) for search in chosen]
        shares_word = {search.id: bool(words(search.text) & words_of[search.barcode]) for search in chosen}
        other_word = [bool(words(search.text) & words_of[drawn[search.id]]) for search in chosen]
        groups = {}
        for label, flag in (("shares_a_word", True), ("shares_no_word", False)):
            group = [search for search in chosen if shares_word[search.id] == flag]
            groups[label] = {"searches": len(group),
                             **{f"found10_{arm}": sum(search.barcode in found10[arm][search.text] for search in group)
                                for arm in ("T", "L")}}
        styles[style] = {
            "searches": len(chosen),
            "pieces_own_mean": statistics.mean(own), "pieces_own_median": statistics.median(own),
            "pieces_drawn_mean": statistics.mean(other), "pieces_drawn_median": statistics.median(other),
            "word_own_share": sum(shares_word.values()) / len(chosen),
            "word_drawn_share": sum(other_word) / len(chosen),
            "by_word": groups,
        }
    result = {"seed": SEED, "min_word": MIN_WORD, "half": "tuning", "searches": len(half.searches),
              "styles": styles, "drawn": drawn}
    (out / "peek.json").write_text(json.dumps(result, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print("Style: pieces found among its own product's names (mean; median) against a drawn product's; searches "
          "sharing a whole word with their own product's names against a drawn product's; found in the first 10 by T "
          "and L, for searches sharing a word and for the rest")
    for style, row in styles.items():
        share, rest = row["by_word"]["shares_a_word"], row["by_word"]["shares_no_word"]
        print(f"  {style:14} {row['searches']:3} searches; pieces {row['pieces_own_mean']:.1%}; "
              f"{row['pieces_own_median']:.1%} against {row['pieces_drawn_mean']:.1%}; "
              f"{row['pieces_drawn_median']:.1%}; a shared word {row['word_own_share']:.1%} against "
              f"{row['word_drawn_share']:.1%}; sharing a word: {share['searches']} searches, T {share['found10_T']}, "
              f"L {share['found10_L']}; the rest: {rest['searches']}, T {rest['found10_T']}, L {rest['found10_L']}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
