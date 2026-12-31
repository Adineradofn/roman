import math
import uuid
from pathlib import Path

from PIL import Image

try:
    from fetch import BASE_DIR
except ImportError:
    from scripts.fetch import BASE_DIR

IMAGES_DIR = BASE_DIR / "data" / "images"
IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")
MOST_IMAGES = 20
BAD_IMAGE = "This file is not an image Roman can use. Choose a PNG, JPG, or WebP file."


def _num(value, least, most, standard):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return standard
    return round(max(least, min(most, value)), 3) if math.isfinite(value) else standard


def file_path(name):
    name = str(name or "")
    path = IMAGES_DIR / name
    return path if name and Path(name).name == name and path.is_file() else None


def add_file(source):
    source = Path(source)
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    target = IMAGES_DIR / f"img-{uuid.uuid4().hex[:12]}.png"
    try:
        with Image.open(source) as img:
            converted = img.convert("RGBA")
            width, height = converted.size
            converted.save(target, format="PNG")
    except Exception as exc:
        target.unlink(missing_ok=True)
        raise ValueError(BAD_IMAGE) from exc
    return {"file": target.name, "name": source.stem[:80] or target.stem, "width": width, "height": height}


def clean(items, duration=None):
    limit = float(duration) if duration and duration > 0 else 86400.0
    result = []
    for item in (items or [])[:MOST_IMAGES] if isinstance(items, list) else []:
        if not isinstance(item, dict) or not file_path(item.get("file")):
            continue
        start = _num(item.get("start", 0), 0, limit, 0)
        end = _num(item.get("end", min(limit, start + 4)), 0, limit, min(limit, start + 4))
        if end - start < 0.1:
            continue
        cl = _num(item.get("crop_l", 0), 0, 0.45, 0)
        cr = _num(item.get("crop_r", 0), 0, 0.45, 0)
        ct = _num(item.get("crop_t", 0), 0, 0.45, 0)
        cb = _num(item.get("crop_b", 0), 0, 0.45, 0)
        if cl + cr > 0.9:
            cr = round(0.9 - cl, 3)
        if ct + cb > 0.9:
            cb = round(0.9 - ct, 3)
        sy_raw = _num(item.get("scale_y", 0), 0, 1.0, 0)
        scale_y = sy_raw if sy_raw >= 0.05 else 0
        result.append({
            "file": item["file"],
            "name": str(item.get("name") or item["file"])[:80],
            "start": start,
            "end": end,
            "x": _num(item.get("x", 0.5), 0.05, 0.95, 0.5),
            "y": _num(item.get("y", 0.4), 0.05, 0.95, 0.4),
            "scale": _num(item.get("scale", 0.35), 0.05, 1.0, 0.35),
            "scale_y": scale_y,
            "crop_l": cl,
            "crop_r": cr,
            "crop_t": ct,
            "crop_b": cb,
            "rotate": _num(item.get("rotate", 0), -180, 180, 0),
        })
    return result
