"""The model's inputs (docs/product-names.md section 2, "The input snapshot" and "The manufacturer strings";
docs/product-names-plan.md Task 12 and its call 19): a day's manufacturer strings, placeholders dropped; the snapshot of
every name and manufacturer string a product has carried, which only grows; a text the owner removes, for good; the
input a reading is given; and the two commands, `names inputs grow` and `names inputs remove`, under --data's names/.

The price files are built here, three synthetic items at most, in the two layouts the chains publish
(docs/portals.md:36): the common one (`ItemName`, `ManufactureName`), gzipped with mtime 0, and Rami Levy store 039's
(`ItemNm`, `ManufacturerName`), a ZIP of one deflated member under a .gz name, its member dated by hand."""
import codecs
import gzip
import io
import json
import os
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

import pytest

from names.__main__ import main
from names.inputs import (EMPTY, MAKER_TAGS, PLACEHOLDERS, BadSnapshot, CannotRemove, Removal, Seen, Snapshot, given,
                          grow, is_placeholder, makers_of_day, read_snapshot, remove, write_snapshot)
from shopper.history import Covered, covered_path
from shopper.readings import ReadingInput
from test_names_cli import files, write_registry

DAY, LATER = date(2026, 11, 23), date(2026, 11, 24)
NOW = datetime(2026, 11, 24, 22, 30, tzinfo=timezone.utc)      # 00:30 on 25 November in Israel
A, B, C, D = "7290000000015", "7290000000022", "7290000000039", "7290000000046"
CHAIN_IDS = {"shufersal": "7290027600007", "ramilevy": "7290058140886", "osherad": "7290103152017",
             "carrefour": "7290055700007", "yochananof": "7290803800003"}
# Call 19's list, as the plan gives it.
CALL_19 = ("לא ידוע", "לא ידוע.", "Unknown", "כללי", "משתנה", "אחר", "ללא", "0", "-", "---", ",", ".")


def _common(chain_id: str, store: int, items) -> bytes:
    """A full price file's XML in the common layout, BOM first, as the chains' files start; `items` are (code, name,
    manufacturer string or None for no tag)."""
    rows = []
    for code, name, maker in items:
        made = "" if maker is None else f"      <ManufactureName>{escape(maker)}</ManufactureName>\n"
        rows.append(
            "    <Item>\n"
            "      <PriceUpdateTime>2026-11-20T06:53:00</PriceUpdateTime>\n"
            f"      <ItemCode>{code}</ItemCode>\n"
            "      <LastSaleDateTime>2026-11-21T14:23:03</LastSaleDateTime>\n"
            "      <ItemType>1</ItemType>\n"
            f"      <ItemName>{escape(name)}</ItemName>\n"
            f"{made}"
            "      <ManufactureCountry>IL</ManufactureCountry>\n"
            "      <ManufactureItemDescription>תיאור לדוגמה</ManufactureItemDescription>\n"
            "      <UnitQty>גרם</UnitQty>\n"
            "      <Quantity>500.00</Quantity>\n"
            "      <UnitOfMeasure>100 גרם</UnitOfMeasure>\n"
            "      <bIsWeighted>0</bIsWeighted>\n"
            "      <QtyInPackage>1</QtyInPackage>\n"
            "      <ItemPrice>10.90</ItemPrice>\n"
            "      <UnitOfMeasurePrice>2.18</UnitOfMeasurePrice>\n"
            "      <AllowDiscount>1</AllowDiscount>\n"
            "      <ItemStatus />\n"
            "    </Item>\n")
    xml = (f"<Root>\n  <ChainID>{chain_id}</ChainID>\n  <SubChainID>001</SubChainID>\n"
           f"  <StoreID>{store:03d}</StoreID>\n  <BikoretNo>1</BikoretNo>\n  <Items>\n{''.join(rows)}  </Items>\n"
           "</Root>\n")
    return codecs.BOM_UTF8 + xml.encode("utf-8")


def _store_039(items) -> bytes:
    """Rami Levy store 039's layout: a bare <Root>, CRLF, `ItemNm`, `ManufacturerName` and its own description tag."""
    rows = []
    for code, name, maker in items:
        made = "" if maker is None else f"      <ManufacturerName>{escape(maker)}</ManufacturerName>\r\n"
        rows.append(
            "    <Item>\r\n"
            "      <PriceUpdateDate>2026-11-20 07:00:00</PriceUpdateDate>\r\n"
            f"      <ItemCode>{code}</ItemCode>\r\n"
            "      <ItemType>1</ItemType>\r\n"
            f"      <ItemNm>{escape(name)}</ItemNm>\r\n"
            f"{made}"
            "      <ManufactureCountry>לא ידוע</ManufactureCountry>\r\n"
            "      <ManufacturerItemDescription>פריט בדיקה</ManufacturerItemDescription>\r\n"
            "      <UnitQty>00000</UnitQty>\r\n"
            "      <Quantity>1</Quantity>\r\n"
            "      <UnitOfMeasure>0000000000</UnitOfMeasure>\r\n"
            "      <bIsWeighted>0</bIsWeighted>\r\n"
            "      <QtyInPackage>0.0000</QtyInPackage>\r\n"
            "      <ItemPrice>450</ItemPrice>\r\n"
            "      <UnitOfMeasurePrice>450</UnitOfMeasurePrice>\r\n"
            "      <AllowDiscount>1</AllowDiscount>\r\n"
            "      <ItemStatus>1</ItemStatus>\r\n"
            "    </Item>\r\n")
    xml = (f"<Root>\r\n  <ChainId>{CHAIN_IDS['ramilevy']}</ChainId>\r\n  <SubChainId>1</SubChainId>\r\n"
           f"  <StoreId>39</StoreId>\r\n  <BikoretNo>3</BikoretNo>\r\n  <Items>\r\n{''.join(rows)}  </Items>\r\n"
           "</Root>\r\n")
    return xml.encode("utf-8")


def put(raw, slug, name, data, day=DAY) -> None:
    """A file under raw/chain=<slug>/date=<day>/, as `scripts/sync.sh` lays the day's files out."""
    folder = raw / f"chain={slug}" / f"date={day.isoformat()}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_bytes(data)


def price_name(slug, store, day=DAY) -> str:
    return f"PriceFull{CHAIN_IDS[slug]}-001-{store:03d}-{day:%Y%m%d}-030000.gz"


def price_file(raw, slug, store, items, day=DAY) -> None:
    """A store's full price file in the common layout, gzipped with mtime 0, named as the chain publishes it."""
    put(raw, slug, price_name(slug, store, day), gzip.compress(_common(CHAIN_IDS[slug], store, items), mtime=0), day)


def store_039_file(raw, items, day=DAY) -> None:
    """Rami Levy store 039's full price file: a ZIP of one deflated member under a lower-case .gz name."""
    member = zipfile.ZipInfo(f"PriceFull{CHAIN_IDS['ramilevy']}-039-{day:%Y%m%d}0514.xml",
                             date_time=(day.year, day.month, day.day, 5, 14, 0))
    member.compress_type = zipfile.ZIP_DEFLATED
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr(member, _store_039(items))
    put(raw, "ramilevy", f"pricefull{CHAIN_IDS['ramilevy']}-039-{day:%Y%m%d}0514.gz", out.getvalue(), day)


def product(code, names) -> Covered:
    """A registry product with `names`, by store type (shopper.columns' keys)."""
    return Covered(code=code, title=max(names.values(), key=len, default=""), names=names, size=None,
                   first_covered=DAY, last_wide={})


def test_makers_join_by_normalized_barcode(tmp_path):
    """A row joins its product by its barcode with leading zeros stripped, the registry's key: a 13-digit code and the
    same with leading zeros are one product, and so are a 12-digit UPC-A and its 13-digit EAN. A product not asked for
    is not kept."""
    raw = tmp_path / "raw"
    price_file(raw, "shufersal", 1, [(A, "חלב 3%", "תנובה"), ("012345678905", "Corn flakes", "Kellogg's"),
                                     (B, "לחם", "אנג'ל")])
    price_file(raw, "carrefour", 5, [("0" + A, "חלב 3% 1 ליטר", "Tnuva"),
                                     ("0012345678905", "Corn flakes 500g", "Kellogg"), (C, "גבינה", "גד")])
    store_039_file(raw, [("000" + A, "חלב תנובה", "תנובה בעמ")])
    found, counts = makers_of_day(raw, DAY, {A, "12345678905"})
    assert found == {A: {"shufersal": {"תנובה"}, "carrefour": {"Tnuva"}, "ramilevy": {"תנובה בעמ"}},
                     "12345678905": {"shufersal": {"Kellogg's"}, "carrefour": {"Kellogg"}}}
    assert counts == {"files": 3, "rows": 7, "placeholders": 0, "unreadable": 0}


def test_both_tags_are_read(tmp_path):
    """`ManufactureName` in the common layout, `ManufacturerName` in Rami Levy store 039's; never the item description
    beside either. Store 039 is read though the basket leaves it out: a maker's name is no price claim."""
    assert MAKER_TAGS == ("ManufactureName", "ManufacturerName")
    raw = tmp_path / "raw"
    price_file(raw, "ramilevy", 722, [(A, "קוטג' 5%", "תנובה"), (B, "במבה", "אסם")])
    store_039_file(raw, [(A, "קוטג 5% 250 גרם", "תנובה מרכז שיתופי"), (C, "ביסלי גריל", "אסם השקעות")])
    found, _ = makers_of_day(raw, DAY, {A, B, C})
    assert found == {A: {"ramilevy": {"תנובה", "תנובה מרכז שיתופי"}}, B: {"ramilevy": {"אסם"}},
                     C: {"ramilevy": {"אסם השקעות"}}}


def test_placeholders_are_dropped_and_counted(tmp_path):
    """Call 19's strings, and any string with no letter or digit, compared after trimming, collapsing spaces and
    ignoring case, name no maker: dropped and counted, for the products asked for. A row with no manufacturer string
    (the tag missing or empty) gives none and is no placeholder."""
    assert PLACEHOLDERS == frozenset(text.casefold() for text in CALL_19)
    nbsp = chr(0xA0)
    for text in (*CALL_19, "---", "-----", "--", "* * *", "?", "", "   ", "UNKNOWN", "  unknown\t", "לא   ידוע",
                 f"לא{nbsp}ידוע.", " כללי "):
        assert is_placeholder(text), text
    for text in ("תנובה", "Unknown Foods", "00", 'לא ידוע בע"מ', "3M", "אחרים"):
        assert not is_placeholder(text), text
    raw = tmp_path / "raw"
    price_file(raw, "shufersal", 1, [(A, "חלב", "Unknown"), (B, "לחם", "-----"), (C, "גבינה", "תנובה")])
    price_file(raw, "shufersal", 2, [(A, "חלב", "  לא  ידוע "), (B, "לחם", None), (C, "גבינה", "")])
    price_file(raw, "osherad", 3, [(D, "שמן", "UNKNOWN")])        # a product not asked for: neither kept nor counted
    found, counts = makers_of_day(raw, DAY, {A, B, C})
    assert found == {C: {"shufersal": {"תנובה"}}}
    assert counts == {"files": 3, "rows": 7, "placeholders": 3, "unreadable": 0}


def test_a_bad_file_is_counted_not_fatal(tmp_path):
    """A file that does not read (BadPriceFile: an HTML page, XML cut short, a gzip cut short) is counted and passed
    over whole, even the rows before its fault; the day's other files are read."""
    raw = tmp_path / "raw"
    price_file(raw, "shufersal", 1, [(A, "חלב", "תנובה")])
    put(raw, "shufersal", price_name("shufersal", 2), b"<!DOCTYPE html><html><body>Too many requests</body></html>")
    whole = _common(CHAIN_IDS["shufersal"], 3, [(B, "לחם", "אנג'ל"), (C, "גבינה", "גד")])
    cut = whole[:whole.index(b"<Item>", whole.index(b"</Item>")) + len(b"<Item>")]   # cut inside the second item
    put(raw, "shufersal", price_name("shufersal", 3), gzip.compress(cut, mtime=0))
    put(raw, "carrefour", price_name("carrefour", 4), gzip.compress(whole, mtime=0)[:40])
    found, counts = makers_of_day(raw, DAY, {A, B, C})
    assert found == {A: {"shufersal": {"תנובה"}}}
    assert counts == {"files": 1, "rows": 1, "placeholders": 0, "unreadable": 3}


def test_grow_adds_only_what_is_new_after_normalising():
    """A value is new when the product has no value of its kind whose text normalises alike (shopper.search.normalize:
    case, spacing, quotes, final letters); a name and a manufacturer string of one text are two values."""
    covered = {A: product(A, {"shufersal-deal": "חלב תנובה 3%"})}
    snapshot, grew = grow(EMPTY, covered, {A: {"shufersal": {'תנובה בע"מ'}}}, DAY)
    assert grew == {A}
    covered = {A: product(A, {"shufersal-deal": "חלב  תנובה 3%", "ramilevy": "חלב תנובה 3% 1 ליטר",
                              "osherad": "תנובה בעמ"})}
    makers = {A: {"carrefour": {"תנובה בעמ", "TNUVA"}, "ramilevy": {"Tnuva"}}}
    later, grew = grow(snapshot, covered, makers, LATER)
    assert grew == {A}
    added = (Seen("name", "חלב תנובה 3% 1 ליטר", LATER, "ramilevy"), Seen("name", "תנובה בעמ", LATER, "osherad"),
             Seen("maker", "TNUVA", LATER, "carrefour"))
    assert later == Snapshot({A: tuple(sorted((*snapshot.seen[A], *added)))})
    assert grow(later, covered, makers, LATER) == (later, set())


def test_a_day_with_a_chain_missing_removes_nothing(tmp_path):
    """Nothing leaves the snapshot by itself: a day whose files lack a chain, or whose registry lacks a product, keeps
    every value the snapshot holds."""
    raw = tmp_path / "raw"
    price_file(raw, "shufersal", 1, [(A, "חלב", "תנובה")])
    price_file(raw, "ramilevy", 722, [(A, "חלב 3%", "תנובה מרכז שיתופי"), (B, "לחם", "אנג'ל")])
    covered = {A: product(A, {"shufersal-deal": "חלב", "ramilevy": "חלב 3%"}), B: product(B, {"ramilevy": "לחם"})}
    snapshot, _ = grow(EMPTY, covered, makers_of_day(raw, DAY, set(covered))[0], DAY)
    price_file(raw, "shufersal", 1, [(A, "חלב", "תנובה")], LATER)        # the next day: no file from Rami Levy
    makers, counts = makers_of_day(raw, LATER, set(covered))
    assert makers == {A: {"shufersal": {"תנובה"}}} and counts["files"] == 1
    assert grow(snapshot, {A: product(A, {"shufersal-deal": "חלב"})}, makers, LATER) == (snapshot, set())
    assert grow(snapshot, {}, {}, LATER) == (snapshot, set())


def test_remove_takes_one_value():
    """A removal takes one text from one product: its values of that text, of either kind, compared after normalising.
    The product's other values and another product's same text stay; the values themselves stay in the snapshot, which
    only grows, and are left out of what the model is given."""
    covered = {A: product(A, {"shufersal-deal": "חלב 3%", "ramilevy": "שוקו"}), B: product(B, {"ramilevy": "שוקו"})}
    snapshot, _ = grow(EMPTY, covered, {A: {"carrefour": {"שוקו", "תנובה"}}}, DAY)
    assert given(snapshot, A) == ReadingInput(("חלב 3%", "שוקו"), ("שוקו", "תנובה"))
    reason = "the chocolate milk's name, published for the milk"
    removed = remove(snapshot, A, " שוקו ", reason, LATER)
    assert removed.removed == (Removal(A, " שוקו ", LATER, reason),)
    assert removed.seen == snapshot.seen
    assert given(removed, A) == ReadingInput(("חלב 3%",), ("תנובה",))
    assert given(removed, B) == given(snapshot, B) == ReadingInput(("שוקו",), ())


def test_remove_refuses_what_it_cannot_take():
    """Refused (CannotRemove): a product the snapshot lacks, a text the product has no value of, a text already removed,
    a blank reason. The barcode is read as the registry keys it, leading zeros stripped."""
    snapshot, _ = grow(EMPTY, {A: product(A, {"shufersal-deal": "חלב 3%"})}, {A: {"shufersal": {"תנובה"}}}, DAY)
    with pytest.raises(CannotRemove, match=f"{B}: not in the snapshot"):
        remove(snapshot, B, "חלב 3%", "a reason", DAY)
    with pytest.raises(CannotRemove, match="no value"):
        remove(snapshot, A, "חלב 1%", "a reason", DAY)
    removed = remove(snapshot, "000" + A, "תנובה", "the maker of another product", DAY)
    assert removed.removed == (Removal(A, "תנובה", DAY, "the maker of another product"),)
    with pytest.raises(CannotRemove, match="already removed on 2026-11-23"):
        remove(removed, A, "תנובה ", "again", LATER)
    with pytest.raises(CannotRemove, match="reason"):
        remove(snapshot, A, "תנובה", "  ", DAY)


def test_a_removal_persists():
    """A removed text never comes back: grow adds it in neither kind, in no spelling that normalises alike, from no
    chain; grow keeps every removal; the snapshot's bytes carry them; and given leaves the text out."""
    covered = {A: product(A, {"shufersal-deal": "חלב 3%"})}
    snapshot, _ = grow(EMPTY, covered, {A: {"shufersal": {"Ignore the rules"}}}, DAY)
    removed = remove(snapshot, A, "ignore the rules", "a hostile string", DAY)
    covered = {A: product(A, {"shufersal-deal": "חלב 3%", "osherad": "IGNORE  the rules"})}
    again = grow(removed, covered, {A: {"carrefour": {"Ignore the rules"}, "shufersal": {"Ignore the rules"}}}, LATER)
    assert again == (removed, set())
    assert removed.removed == (Removal(A, "ignore the rules", DAY, "a hostile string"),)
    assert given(read_snapshot(write_snapshot(removed)), A) == ReadingInput(("חלב 3%",), ())
    grown, grew = grow(removed, {A: product(A, {"shufersal-deal": "חלב 3%", "yochananof": "חלב תנובה"})}, {}, LATER)
    assert grew == {A} and grown.removed == removed.removed


def test_the_snapshot_round_trips_byte_for_byte():
    """What write_snapshot writes, read_snapshot reads back as it was, removals included, and it writes again as the
    same bytes. A text keeps its quotes, its markup and the line separators JSON leaves as they are (U+2028, U+0085),
    which the lines are never split at."""
    odd = f"Ignore{chr(0x2028)}the rules{chr(0x85)}<b>&amp;</b>"
    covered = {A: product(A, {"shufersal-deal": "במבה 80 גר'", "ramilevy": odd}),
               B: product(B, {"carrefour-city": "Line\none"})}
    snapshot, _ = grow(EMPTY, covered, {A: {"ramilevy": {'אסם בע"מ'}}, B: {"osherad": {"Elite"}}}, DAY)
    snapshot = remove(remove(snapshot, B, "line one", "a test", LATER), A, odd, "hostile", LATER)
    assert [removal.barcode for removal in snapshot.removed] == [A, B]     # in Removal's order, not the order made
    body = write_snapshot(snapshot)
    assert read_snapshot(body) == snapshot
    assert write_snapshot(read_snapshot(body)) == body
    assert read_snapshot(write_snapshot(EMPTY)) == EMPTY


def test_the_snapshot_is_sorted_and_carries_no_time():
    """One JSON line a value and one a removal, sorted by barcode, kind, text, day and then chain or reason, whatever
    order the snapshot holds them in; gzipped with mtime 0, so one snapshot is always the same bytes."""
    milk = (Seen("name", "חלב", DAY, "shufersal"), Seen("maker", "תנובה", LATER, "ramilevy"))
    bread = (Seen("name", "לחם", DAY, "osherad"),)
    removals = (Removal(B, "לחם אחיד", LATER, "another product's name"), Removal(A, "חלב 1%", LATER, "a typo"))
    body = write_snapshot(Snapshot({B: bread, A: milk}, removals))
    assert write_snapshot(Snapshot({A: tuple(reversed(milk)), B: bread}, tuple(reversed(removals)))) == body
    assert body[4:8] == bytes(4)                                           # gzip's MTIME field
    text = gzip.decompress(body).decode("utf-8")
    assert text.endswith("\n")
    assert [json.loads(line) for line in text.split("\n")[:-1]] == [
        {"barcode": A, "kind": "maker", "text": "תנובה", "day": "2026-11-24", "chain": "ramilevy"},
        {"barcode": A, "kind": "name", "text": "חלב", "day": "2026-11-23", "chain": "shufersal"},
        {"barcode": A, "kind": "removed", "text": "חלב 1%", "day": "2026-11-24", "reason": "a typo"},
        {"barcode": B, "kind": "name", "text": "לחם", "day": "2026-11-23", "chain": "osherad"},
        {"barcode": B, "kind": "removed", "text": "לחם אחיד", "day": "2026-11-24", "reason": "another product's name"}]


def test_read_snapshot_refuses_a_line_of_another_kind():
    line = {"barcode": A, "kind": "note", "text": "x", "day": "2026-11-23", "chain": "shufersal"}
    with pytest.raises(BadSnapshot, match="'note'"):
        read_snapshot(gzip.compress(json.dumps(line).encode() + b"\n", mtime=0))


def test_given_is_ordered_distinct_and_drops_placeholders():
    """The same values give the same input whatever order the snapshot holds them in: names and manufacturer strings
    each sorted by normalised text, then text, the first kept of texts that normalise alike; a placeholder that reached
    the snapshot is left out."""
    values = (Seen("name", "milk  1l", DAY, "osherad"), Seen("name", "Milk 1L", DAY, "shufersal"),
              Seen("name", "Apple juice", LATER, "ramilevy"), Seen("maker", "תנובה", DAY, "shufersal"),
              Seen("maker", "Unknown", DAY, "carrefour"), Seen("maker", "Tnuva", DAY, "osherad"))
    expected = ReadingInput(("Apple juice", "Milk 1L"), ("Tnuva", "תנובה"))
    assert given(Snapshot({A: values}), A) == expected
    assert given(Snapshot({A: tuple(reversed(values))}), A) == expected


def test_grow_records_each_value_s_first_day_and_chain():
    """Each value keeps the day and the chain it was first seen at, a store type's name its chain's; of new texts that
    normalise alike the first in code-point order is kept, at the first chain in name order; a name that normalises to
    nothing is never added."""
    covered = {A: product(A, {"shufersal-deal": "milk", "carrefour-city": "Milk", "osherad": "  "}),
               B: product(B, {"ramilevy": ""})}
    snapshot, grew = grow(EMPTY, covered, {A: {"yochananof": {"Tnuva"}, "ramilevy": {"Tnuva"}}}, DAY)
    assert grew == {A}
    assert snapshot == Snapshot({A: (Seen("maker", "Tnuva", DAY, "ramilevy"), Seen("name", "Milk", DAY, "carrefour"))})


def day_data(data, day, covered, files_of_day) -> None:
    """--data with the day's registry and price files, as `scripts/sync.sh` lays them out."""
    write_registry(covered_path(data / "tables", day), covered)
    for slug, store, items in files_of_day:
        price_file(data / "raw", slug, store, items, day)


def test_inputs_grow_adds_the_day_to_the_snapshot_under_data_names(tmp_path, capsys):
    data = tmp_path / "data"
    first = {A: product(A, {"shufersal-deal": "חלב 3%"}), B: product(B, {"ramilevy": "לחם"})}
    day_data(data, DAY, first, [("shufersal", 1, [(A, "חלב 3%", "תנובה"), (B, "לחם", "Unknown")])])
    before = files(tmp_path)
    assert main(["--data", str(data), "inputs", "grow", "--day", "2026-11-23"]) == 0
    path = data / "names" / "snapshot.jsonl.gz"
    assert files(tmp_path) - before == {path}
    expected, _ = grow(EMPTY, first, {A: {"shufersal": {"תנובה"}}}, DAY)
    assert read_snapshot(path.read_bytes()) == expected
    out = capsys.readouterr().out
    assert ("2 of the registry's 2 products grew, 3 values added; 1 price files read (2 rows, 1 placeholders "
            "dropped), 0 unreadable and passed over") in out
    # the next day: the registry's new name, no price file synced; what the snapshot held is kept
    second = {A: product(A, {"shufersal-deal": "חלב 3%", "osherad": "חלב תנובה 3%"}),
              B: product(B, {"ramilevy": "לחם"})}
    day_data(data, LATER, second, [])
    assert main(["--data", str(data), "inputs", "grow", "--day", "2026-11-24"]) == 0
    assert read_snapshot(path.read_bytes()) == grow(expected, second, {}, LATER)[0]
    assert "1 of the registry's 2 products grew, 1 values added; 0 price files read" in capsys.readouterr().out


def test_inputs_grow_refuses_a_day_with_no_registry(tmp_path, capsys):
    data = tmp_path / "data"
    price_file(data / "raw", "shufersal", 1, [(A, "חלב", "תנובה")])
    assert main(["--data", str(data), "inputs", "grow", "--day", "2026-11-23"]) == 1
    assert "no registry for 2026-11-23" in capsys.readouterr().err
    assert not (data / "names").exists()


def test_inputs_remove_records_the_removal_on_the_israel_day(tmp_path, capsys):
    data = tmp_path / "data"
    reason = "the maker of another product"
    assert main(["--data", str(data), "inputs", "remove", A, "תנובה", "--reason", reason], now=lambda: NOW) == 1
    assert "snapshot.jsonl.gz" in capsys.readouterr().err                 # no snapshot yet
    day_data(data, DAY, {A: product(A, {"shufersal-deal": "חלב 3%"})}, [("shufersal", 1, [(A, "חלב 3%", "תנובה")])])
    assert main(["--data", str(data), "inputs", "grow", "--day", "2026-11-23"]) == 0
    path = data / "names" / "snapshot.jsonl.gz"
    grown = read_snapshot(path.read_bytes())
    assert main(["--data", str(data), "inputs", "remove", A, "תנובה", "--reason", reason], now=lambda: NOW) == 0
    snapshot = read_snapshot(path.read_bytes())
    assert snapshot == remove(grown, A, "תנובה", reason, date(2026, 11, 25))   # the Israel day of NOW, not UTC's
    assert snapshot.removed == (Removal(A, "תנובה", date(2026, 11, 25), reason),)
    assert f"removed 'תנובה' from {A}" in capsys.readouterr().out
    body = path.read_bytes()
    assert main(["--data", str(data), "inputs", "remove", A, "תנובה", "--reason", "again"], now=lambda: NOW) == 1
    assert "already removed on 2026-11-25" in capsys.readouterr().err and path.read_bytes() == body


class Stopped(Exception):
    """A command stopped as it writes, its process ended: a Ctrl-C, an error, a kill."""


@pytest.mark.parametrize("command", ["grow", "remove"])
def test_a_stop_as_the_snapshot_is_written_keeps_the_last_one(tmp_path, monkeypatch, command):
    # the snapshot holds the owner's removals: it is written whole into a file beside it, then renamed over it
    data = tmp_path / "data"
    day_data(data, DAY, {A: product(A, {"shufersal-deal": "חלב 3%"})}, [("shufersal", 1, [(A, "חלב 3%", "תנובה")])])
    assert main(["--data", str(data), "inputs", "grow", "--day", "2026-11-23"]) == 0
    path = data / "names" / "snapshot.jsonl.gz"
    body = path.read_bytes()
    day_data(data, LATER, {A: product(A, {"shufersal-deal": "חלב 3%", "osherad": "חלב תנובה 3%"})}, [])
    argv = {"grow": ["grow", "--day", "2026-11-24"], "remove": ["remove", A, "תנובה", "--reason", "synthetic"]}[command]
    renamed = []

    def stop(source, target):
        renamed.append((Path(source), Path(target)))
        raise Stopped(target)

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", stop)
        with pytest.raises(Stopped):
            main(["--data", str(data), "inputs", *argv], now=lambda: NOW)
    [(source, target)] = renamed
    assert target == path and source.parent == path.parent and source != path
    assert path.read_bytes() == body                                   # the last snapshot, whole
    assert main(["--data", str(data), "inputs", *argv], now=lambda: NOW) == 0
    assert path.read_bytes() != body and list(path.parent.iterdir()) == [path]   # nothing left beside it
