"""Price files: the items one full price file lists, read alike from both layouts it comes in.

A full price file holds `<Item>` records. Two layouts are read (docs/portals.md): the common one,
which names an item's name `ItemName` and its update time `PriceUpdateTime`, and Rami Levy store
039's, which names them `ItemNm` and `PriceUpdateDate`; the other fields share their names. A file
is a gzip (one body), a ZIP (every file in it, in archive order, folders skipped), or plain XML with
or without a UTF-8 BOM, told apart by their first bytes as the collector's payload check tells them.
Each body must start like XML and parse whole. Each field is the element's text with the whitespace
around it stripped, and "" when the element is missing or empty. `bIsWeighted`, the chain's own mark that a
row is sold by weight (the same tag in both layouts), is kept as published.

An empty file, an HTML page, a bad gzip or ZIP, or a body that does not start like XML or does not
parse is refused with BadPriceFile, its message starting with the file's name. Items are read one at
a time and each is cleared once its fields are taken, so a file of 15,000 items (12 MB) is held as
its bytes and the items read, never as a whole tree.
"""
import gzip
import io
import xml.etree.ElementTree as ET
import zipfile
import zlib
from collections.abc import Iterator
from dataclasses import dataclass

from collector.payload import GZIP_MAGIC, XML_STARTS, ZIP_MAGICS

NAME_TAGS = ("ItemName", "ItemNm")
UPDATED_TAGS = ("PriceUpdateTime", "PriceUpdateDate")


class BadPriceFile(Exception):
    """A file is not a readable price file: empty, HTML, a bad gzip or ZIP, or XML that does not parse."""


@dataclass(frozen=True)
class Item:
    """One `<Item>`: `ItemCode`, the name, `ItemPrice`, `Quantity`, `UnitQty`, `UnitOfMeasure`, the update time and
    `bIsWeighted` as published, "" when missing."""
    code: str
    name: str
    price: str
    quantity: str
    unit: str
    unit_of_measure: str
    updated: str
    weighed: str


def read_items(name: str, data: bytes) -> list[Item]:
    """The items in `data`, in file order; `name` goes in a refusal's message."""
    return [item for body in bodies(name, data) for item in _parse(name, body)]


def bodies(name: str, data: bytes) -> list[bytes]:
    """The XML bodies `data` holds, told apart by its first bytes: a ZIP's every file, a gzip's one body, or `data`
    itself. A bad gzip or ZIP is refused with BadPriceFile, `name` first; each body is checked as it is parsed, by
    `parse_events` (the promotion reader, `shopper.promofile`, reads the same layouts through both)."""
    if data.startswith(ZIP_MAGICS):
        return _zip_bodies(name, data)
    if data.startswith(GZIP_MAGIC):
        try:
            return [gzip.decompress(data)]
        except (EOFError, OSError, zlib.error) as exc:  # cut short; bad CRC, length or header; bad data
            raise BadPriceFile(f"{name}: the gzip is cut short or corrupt ({exc})") from exc
    return [data]


def _zip_bodies(name: str, data: bytes) -> list[bytes]:
    """Every file in the ZIP, in archive order; directory entries hold no file and are skipped."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members = [member for member in archive.infolist() if not member.is_dir()]
            return [archive.read(member) for member in members]
    except Exception as exc:  # untrusted bytes: zipfile, zlib, bz2 and lzma fail in more ways than a list holds
        raise BadPriceFile(f"{name}: the zip is cut short or corrupt ({type(exc).__name__}: {exc})") from exc


def parse_events(name: str, body: bytes, events: tuple[str, ...]) -> Iterator[tuple[str, ET.Element]]:
    """`iterparse`'s `events` over one XML body, for the price and the promotion readers alike. A body that does not
    start like XML (empty, HTML or unknown) or does not parse is refused with BadPriceFile, `name` first."""
    if not body.startswith(XML_STARTS):
        raise BadPriceFile(f"{name}: not XML (it starts {body[:8]!r})")  # empty, HTML or unknown
    try:
        yield from ET.iterparse(io.BytesIO(body), events=events)
    except ET.ParseError as exc:
        raise BadPriceFile(f"{name}: the XML does not parse ({exc})") from exc


def _parse(name: str, body: bytes) -> list[Item]:
    """The `<Item>`s in one XML body, each cleared once read."""
    items = []
    for _, element in parse_events(name, body, ("end",)):
        if element.tag == "Item":
            items.append(Item(
                code=field_text(element, "ItemCode"),
                name=field_text(element, *NAME_TAGS),
                price=field_text(element, "ItemPrice"),
                quantity=field_text(element, "Quantity"),
                unit=field_text(element, "UnitQty"),
                unit_of_measure=field_text(element, "UnitOfMeasure"),
                updated=field_text(element, *UPDATED_TAGS),
                weighed=field_text(element, "bIsWeighted"),
            ))
            element.clear()
    return items


def field_text(item: ET.Element, *tags: str) -> str:
    """The stripped text of the first of `tags` the item has; "" when it has none of them. Public for the names
    package's reader of manufacturer strings (offline/names/inputs.py), which reads the same items."""
    for tag in tags:
        element = item.find(tag)
        if element is not None:
            return (element.text or "").strip()
    return ""
