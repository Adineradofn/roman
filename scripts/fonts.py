"""Fonts the user added for subtitles and hooks, kept in data/fonts/."""

import base64
import hashlib
import os
import re
import struct
from functools import lru_cache
from io import BytesIO
from pathlib import Path

FONTS_DIR = Path(__file__).resolve().parent.parent / "data" / "fonts"
BUILTIN_FONTS_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FONT_EXTENSIONS = (".ttf", ".otf")
ASS_FONT_NAME = "RomanCaption"
_BASE64 = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
_ASS_TEXT = bytes.maketrans(_BASE64, bytes(range(33, 97)))


class FontError(ValueError):
    """The reason is a short code that the page translates."""


def _tables(data):
    """Return {tag: (directory position, offset, length)} of a font file."""
    if data[:4] not in (b"\0\1\0\0", b"OTTO", b"true"):
        raise FontError("unsupported")
    tables = {}
    for index in range(struct.unpack_from(">H", data, 4)[0]):
        position = 12 + 16 * index
        tag, _, offset, length = struct.unpack_from(">4sLLL", data, position)
        tables[tag] = (position, offset, length)
    return tables


def _describe(data):
    from PIL import ImageFont

    try:
        tables = _tables(data)
        if b"fvar" in tables:
            raise FontError("variable")
        em = struct.unpack_from(">H", data, tables[b"head"][1] + 18)[0]
        up = down = 0
        if b"OS/2" in tables:
            up, down = struct.unpack_from(">hh", data, tables[b"OS/2"][1] + 74)
        if up + down == 0:
            up, down = struct.unpack_from(">hh", data, tables[b"hhea"][1] + 4)
            down = -down
        if em <= 0 or up + down <= 0 or b"name" not in tables:
            raise FontError("unsupported")
        font = ImageFont.truetype(BytesIO(data), size=40)
        font.getmask("Aa")
        family, style = font.getname()
    except FontError:
        raise
    except Exception as exc:
        raise FontError("unsupported") from exc
    name = " ".join(part for part in (family, style) if part and part != "Regular") or "Font"
    return {"name": name, "line": (up + down) / em, "descent": down / em}


@lru_cache(maxsize=64)
def _saved_font(path, modified):
    return _describe(Path(path).read_bytes())


def find(font_id):
    """Return the path of an added or built-in font, or None for the standard font."""
    name = str(font_id or "")
    if not re.fullmatch(r"[a-z0-9-]+\.(ttf|otf)", name):
        return None
    for folder in (FONTS_DIR, BUILTIN_FONTS_DIR):
        path = folder / name
        if path.is_file():
            return path
    return None


def describe(path):
    """Return the name of a font and its line height and descent, both per em."""
    return _saved_font(str(path), path.stat().st_mtime_ns)


def list_fonts():
    fonts, seen = [], set()
    for folder in (FONTS_DIR, BUILTIN_FONTS_DIR):
        if not folder.is_dir():
            continue
        for path in sorted(folder.iterdir()):
            if path.name in seen:
                continue
            try:
                if find(path.name):
                    fonts.append({"id": path.name, **describe(path)})
                    seen.add(path.name)
            except (OSError, FontError):
                continue
    return sorted(fonts, key=lambda font: font["name"].casefold())


def add(source):
    """Copy a font file into data/fonts/ and return its id."""
    source = Path(source)
    if source.suffix.lower() not in FONT_EXTENSIONS:
        raise FontError("unsupported")
    data = source.read_bytes()
    slug = re.sub(r"[^a-z0-9]+", "-", _describe(data)["name"].lower()).strip("-")[:60].strip("-") or "font"
    target = FONTS_DIR / f"{slug}-{hashlib.sha256(data).hexdigest()[:8]}{source.suffix.lower()}"
    if not target.is_file():
        FONTS_DIR.mkdir(parents=True, exist_ok=True)
        part = target.with_name(target.name + ".part")
        try:
            part.write_bytes(data)
            os.replace(part, target)
        finally:
            part.unlink(missing_ok=True)
    return target.name


def _renamed(data, name):
    """Return the font under another name, so an installed font is never used instead."""
    records = [(1, name), (2, "Regular"), (4, name), (6, name)]
    texts = [text.encode("utf-16-be") for _, text in records]
    table = struct.pack(">HHH", 0, len(records), 6 + 12 * len(records))
    offset = 0
    for (name_id, _), text in zip(records, texts):
        table += struct.pack(">HHHHHH", 3, 1, 0x409, name_id, len(text), offset)
        offset += len(text)
    table += b"".join(texts)
    data = bytearray(data)
    data += b"\0" * (-len(data) % 4)
    struct.pack_into(">LL", data, _tables(data)[b"name"][0] + 8, len(data), len(table))
    return bytes(data + table)


def ass_section(path):
    """Return the [Fonts] section that puts the font inside an .ass file as ASS_FONT_NAME."""
    data = _renamed(path.read_bytes(), ASS_FONT_NAME)
    text = base64.b64encode(data).rstrip(b"=").translate(_ASS_TEXT).decode("ascii")
    lines = [text[i:i + 80] for i in range(0, len(text), 80)]
    return ["[Fonts]", f"fontname: {ASS_FONT_NAME}_0{path.suffix}", *lines, ""]
