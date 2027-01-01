"""Draw hook text, including emoji, as a transparent image."""

import math

HOOK_FONT_SIZE = 64
HOOK_OUTLINE = 3
HOOK_OUTLINES = {"none": 0, "thin": 2, "medium": 3, "thick": 6}
HOOK_SIDE_MARGIN = 40
HOOK_LINE_HEIGHT = 1.2
TEXT_FONT_CANDIDATES = [
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
]
TEXT_REGULAR_CANDIDATES = [
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
]
EMOJI_FONT_CANDIDATES = [
    r"C:\Windows\Fonts\seguiemj.ttf",
    r"C:\Windows\Fonts\seguisym.ttf",
    "/System/Library/Fonts/Apple Color Emoji.ttc",
]


def _is_emoji_cp(cp):
    return (
        0x1F000 <= cp <= 0x1FAFF  # pictographs, symbols, supplemental
        or 0x2600 <= cp <= 0x27BF  # misc symbols / dingbats
        or 0x2300 <= cp <= 0x23FF  # misc technical (some emoji)
        or 0x2B00 <= cp <= 0x2BFF  # arrows/symbols
        or 0x1F1E6 <= cp <= 0x1F1FF  # flags
        or 0x1F3FB <= cp <= 0x1F3FF  # skin tones
        or cp in (0x200D, 0xFE0F, 0xFE0E, 0x20E3)  # joiner/selectors/keycap
        or 0xE0020 <= cp <= 0xE007F  # tag sequences
    )

def _is_emoji_base(cp):
    return _is_emoji_cp(cp) and cp not in (0x200D, 0xFE0F, 0xFE0E, 0x20E3) and not (0x1F3FB <= cp <= 0x1F3FF)

def split_hook_segments(text):
    """Split text into [('text', str), ('emoji', str)] preserving order."""
    segments = []
    buf = []
    buf_kind = None
    chars = list(text)
    i = 0
    while i < len(chars):
        ch = chars[i]
        cp = ord(ch)
        if _is_emoji_base(cp) or (buf_kind == "emoji" and cp in (0x200D, 0xFE0F, 0xFE0E, 0x20E3) or (0x1F3FB <= cp <= 0x1F3FF)):
            if buf_kind != "emoji":
                if buf:
                    segments.append((buf_kind, "".join(buf)))
                buf = [ch]
                buf_kind = "emoji"
            else:
                buf.append(ch)
            i += 1
            while i < len(chars):
                ncp = ord(chars[i])
                if ncp in (0xFE0F, 0xFE0E, 0x20E3) or (0x1F3FB <= ncp <= 0x1F3FF):
                    buf.append(chars[i])
                    i += 1
                    continue
                if ncp == 0x200D:
                    buf.append(chars[i])
                    i += 1
                    if i < len(chars):
                        buf.append(chars[i])
                        i += 1
                        while i < len(chars) and (ord(chars[i]) in (0xFE0F, 0xFE0E, 0x20E3) or (0x1F3FB <= ord(chars[i]) <= 0x1F3FF)):
                            buf.append(chars[i])
                            i += 1
                    continue
                break
            continue
        else:
            if buf_kind != "text":
                if buf:
                    segments.append((buf_kind, "".join(buf)))
                buf = [ch]
                buf_kind = "text"
            else:
                buf.append(ch)
            i += 1
    if buf:
        segments.append((buf_kind, "".join(buf)))
    merged = []
    for kind, s in segments:
        if not s:
            continue
        if merged and merged[-1][0] == kind:
            merged[-1] = (kind, merged[-1][1] + s)
        else:
            merged.append((kind, s))
    return merged

def outline_width(font_size, outline="medium"):
    """The outline grows with the text; HOOK_OUTLINE belongs to the standard size."""
    base = HOOK_OUTLINES.get(outline, HOOK_OUTLINE) if isinstance(outline, str) else HOOK_OUTLINE
    if base <= 0:
        return 0
    return max(1, round(base * font_size / HOOK_FONT_SIZE))


def image_pad(font_size, outline="medium"):
    """Empty space around the text, so that outlines and tall emoji fit."""
    return outline_width(font_size, outline) + max(2, font_size // 16)


def _emoji_outline(emoji, width):
    """A black shape around the emoji in a transparent image."""
    from PIL import Image, ImageChops

    shape = emoji.getchannel("A")
    grown = shape
    for radius in range(1, width + 1):
        steps = 8 * radius
        for step in range(steps):
            angle = 2 * math.pi * step / steps
            grown = ImageChops.lighter(grown, ImageChops.offset(shape, round(radius * math.cos(angle)), round(radius * math.sin(angle))))
    outline = Image.new("RGBA", emoji.size, (0, 0, 0, 255))
    outline.putalpha(grown)
    return outline


def _load_font(candidates, size):
    from PIL import ImageFont

    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except Exception:
            continue
    return ImageFont.load_default()


def _has_letter(font, letter):
    """True unless the font draws this letter as its "missing" box."""
    missing, drawn = font.getmask("\U0010FFFF"), font.getmask(letter)
    return letter.isspace() or drawn.size != missing.size or bytes(drawn) != bytes(missing)


def _line_parts(line, fonts):
    """Split a line by font. Letters the chosen font lacks use the standard one."""
    parts = []
    for kind, part in split_hook_segments(line):
        if kind == "emoji":
            part = part.replace("\ufe0f", "").replace("\ufe0e", "")
        if kind == "emoji" or fonts["text"] is fonts["standard"]:
            parts.append((kind, part))
            continue
        for letter in part:
            use = "text" if _has_letter(fonts["text"], letter) else "standard"
            if parts and parts[-1][0] == use:
                parts[-1] = (use, parts[-1][1] + letter)
            else:
                parts.append((use, letter))
    return parts


def _line_width(line, fonts):
    return sum(fonts[kind].getlength(part) for kind, part in _line_parts(line, fonts))


def wrap_hook(text, limit, fonts):
    """Break text into lines no wider than limit."""
    lines = []
    for row in str(text).replace("\r", "").split("\n"):
        line = ""
        for word in row.split():
            joined = f"{line} {word}".strip()
            if _line_width(joined, fonts) <= limit:
                line = joined
                continue
            if line:
                lines.append(line)
            line = word
            while _line_width(line, fonts) > limit and len(line) > 1:
                size = len(line) - 1
                while size > 1 and _line_width(line[:size], fonts) > limit:
                    size -= 1
                lines.append(line[:size])
                line = line[size:]
        if line:
            lines.append(line)
    return lines


def draw_hook(text, frame_width, font_size=HOOK_FONT_SIZE, font=None, color="#ffffff", align="center", outline="medium", bold=True, box=False):
    """Return a tightly sized RGBA image. The text starts image_pad(font_size) px inside it.

    font is the path of a font to use instead of the standard one.
    """
    from PIL import Image, ImageDraw

    candidates = TEXT_FONT_CANDIDATES if bold else TEXT_REGULAR_CANDIDATES
    standard = _load_font(candidates, font_size)
    fonts = {
        "text": _load_font([str(font), *candidates], font_size) if font else standard,
        "standard": standard,
        "emoji": _load_font(EMOJI_FONT_CANDIDATES, font_size),
    }
    lines = wrap_hook(text, frame_width - 2 * HOOK_SIDE_MARGIN, fonts)
    if not lines:
        return None
    widths = [_line_width(line, fonts) for line in lines]
    ascent, descent = fonts["text"].getmetrics()
    side = 0
    if font:
        side = font_size // 4
        for line in lines:
            for kind, part in _line_parts(line, fonts):
                _, top, _, bottom = fonts[kind].getbbox(part, anchor="ls")
                ascent, descent = max(ascent, round(-top)), max(descent, round(bottom))
    step = round(font_size * HOOK_LINE_HEIGHT)
    pad = image_pad(font_size, outline)
    box_pad = max(8, font_size // 5) if box else 0
    stroke = outline_width(font_size, outline)
    width = round(max(widths)) + 2 * (pad + side + box_pad)
    height = step * (len(lines) - 1) + ascent + descent + 2 * (pad + box_pad)
    text_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    emoji_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw_text, draw_emoji = ImageDraw.Draw(text_layer), ImageDraw.Draw(emoji_layer)
    if box:
        draw_text.rounded_rectangle((0, 0, width - 1, height - 1), radius=max(8, font_size // 4), fill=(0, 0, 0, 165))
    has_emoji = False
    for index, line in enumerate(lines):
        if align == "left":
            x = pad + side + box_pad
        elif align == "right":
            x = width - pad - side - box_pad - widths[index]
        else:
            x = (width - widths[index]) / 2
        baseline = pad + box_pad + ascent + index * step
        for kind, part in _line_parts(line, fonts):
            if kind == "emoji":
                has_emoji = True
                draw_emoji.text((x, baseline), part, font=fonts[kind], anchor="ls", embedded_color=True)
            else:
                draw_text.text(
                    (x, baseline), part, font=fonts[kind], anchor="ls", fill=color,
                    stroke_width=stroke, stroke_fill=(0, 0, 0, 255),
                )
            x += fonts[kind].getlength(part)
    if not has_emoji:
        return text_layer
    if stroke > 0:
        image = _emoji_outline(emoji_layer, stroke)
        image.alpha_composite(text_layer)
    else:
        image = text_layer
    image.alpha_composite(emoji_layer)
    return image
