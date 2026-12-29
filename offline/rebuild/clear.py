"""`clear`: a day's copied files deleted once its chains are read, with what a killed copy of one left and the tables the
report does not read (docs/rebuild-past-days.md, "The steps"). The store lists stay, which a later day may need, and so
do the items tables and every table's report."""
from datetime import date
from pathlib import Path

from basket.chains import SLUGS
from basket.extract import table_path
from rebuild.fetch import files, half_copied
from rebuild.notes import inside, remove
from shopper.items import texts_path
from shopper.promos import promotions_path


def clear(home: Path, day: date) -> int:
    """Delete them; how many files there were. Every path is looked at before the first is deleted, so a Refused leaves
    them all."""
    raw, tables = home / "raw", home / "tables"
    paths = [path for slug in SLUGS
             for path in (*files(raw, slug, day), *half_copied(raw, slug, day), table_path(tables, slug, day),
                          promotions_path(tables, slug, day), texts_path(tables, slug, day)) if path.exists()]
    for path in paths:
        inside(home, path)
    for path in paths:
        remove(home, path)
    return len(paths)
