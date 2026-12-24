"""The offline names package (docs/product-names.md; docs/product-names-plan.md, call 10): the work on the product
names run by hand on the owner's Mac, never in the site run. From a worktree:

    PYTHONPATH=src:offline $PY -m names --data ../il-grocery-prices/data <command>

`--data` is the main checkout's `data/`; every file a command writes, but the document of misses, is under its `names/`,
so the files stay in one place whichever worktree runs them. `names.archive` is the one way the Mac reaches the archive
bucket; `names.searches` draws, loads and freezes the test searches.
"""
