"""Make the repo's social preview image: 1280x640 PNG, flat shapes and text only.

The name and one-line description come from project.json unless given on the
command line. No game art, logos or sprites, ever (CLAUDE.md sections 3 and 6).

Font: Aileron Regular as embedded in Pillow (ImageFont.load_default with a
size, Pillow 10.1 or later with FreeType). Its licence is recorded in NOTICE.
That copy covers printable ASCII only, so other characters are refused rather
than drawn as boxes.

The output is deterministic: the same inputs and the same locked Pillow give
the same pixels and the same bytes. --check compares the pixels of the
committed image with a fresh render.

Examples:
  python tools/social_preview.py
  python tools/social_preview.py --check
  python tools/social_preview.py --name bc-demo --description "Short line." --out /tmp/p.png

Exit codes: 0 ok, 1 the committed image is stale or missing (--check),
2 bad input (text too long, unsupported characters, no FreeType).
"""

from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, features

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = Path(".github/social-preview.png")
WIDTH, HEIGHT = 1280, 640
MARGIN = 96
BACKGROUND = (20, 33, 61)
ACCENT = (252, 163, 17)
TEXT = (255, 255, 255)
MUTED = (201, 209, 224)
FOOTER = "Unofficial fan project. Not affiliated with or endorsed by PONOS Corp."


class InputError(Exception):
    pass


def _font(size: int) -> ImageFont.FreeTypeFont:
    if not features.check("freetype2"):
        raise InputError("this Pillow build has no FreeType support; install the locked Pillow")
    font = ImageFont.load_default(size=size)
    if not isinstance(font, ImageFont.FreeTypeFont):
        raise InputError("Pillow did not return a scalable default font (needs Pillow 10.1+)")
    return font


def _check_chars(label: str, text: str) -> None:
    bad = sorted({c for c in text if not (" " <= c <= "~")})
    if bad:
        raise InputError(f"{label} has characters the bundled font cannot draw: {bad!r}. "
                         "Use plain ASCII.")


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=font) <= width:
            current = trial
            continue
        if not current:
            raise InputError(f"the word {word!r} is too wide for the image")
        lines.append(current)
        current = word
    if current:
        lines.append(current)
    return lines


def render(name: str, description: str, url: str) -> Image.Image:
    for label, text in (("name", name), ("description", description), ("url", url)):
        _check_chars(label, text)
    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)
    text_width = WIDTH - 2 * MARGIN

    # Flat shapes: a left accent bar, a bottom band and three squares.
    draw.rectangle((0, 0, 24, HEIGHT), fill=ACCENT)
    draw.rectangle((0, HEIGHT - 120, WIDTH, HEIGHT), fill=(14, 23, 43))
    for i in range(3):
        x = WIDTH - MARGIN - 40 - i * 56
        draw.rectangle((x, 72, x + 40, 112), fill=ACCENT if i == 0 else MUTED)

    size = 104
    while True:
        title_font = _font(size)
        if draw.textlength(name, font=title_font) <= text_width - 200 or size <= 56:
            break
        size -= 4
    if draw.textlength(name, font=title_font) > text_width:
        raise InputError("the name is too long for the image; shorten it")
    draw.text((MARGIN, 150), name, font=title_font, fill=TEXT)

    body_font = _font(44)
    lines = _wrap(draw, description, body_font, text_width)
    if len(lines) > 3:
        raise InputError("the description needs more than three lines; shorten it")
    y = 150 + size + 48
    for line in lines:
        draw.text((MARGIN, y), line, font=body_font, fill=MUTED)
        y += 60

    small = _font(26)
    draw.text((MARGIN, HEIGHT - 96), url, font=small, fill=TEXT)
    draw.text((MARGIN, HEIGHT - 56), FOOTER, font=small, fill=MUTED)
    return image


def to_png(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=False, compress_level=9)
    return buffer.getvalue()


def load_project(root: Path) -> dict:
    return json.loads((root / "project.json").read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Render the 1280x640 social preview PNG from project.json.",
        epilog=(
            "examples:\n"
            "  python tools/social_preview.py\n"
            "  python tools/social_preview.py --check\n"
            "exit codes: 0 ok, 1 committed image stale or missing, 2 bad input"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--name")
    parser.add_argument("--description")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--check", action="store_true", help="compare with the committed image")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    out = args.out or root / OUTPUT
    try:
        project = load_project(root)
        image = render(args.name or project["repo_name"],
                       args.description or project.get("description", ""),
                       project["repo_url"])
    except (InputError, OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        print("what to do: fix project.json or the arguments, then rerun.", file=sys.stderr)
        return 2
    if args.check:
        if not out.is_file():
            print(f"FAIL {out} is missing. What to do: run `python tools/social_preview.py`.",
                  file=sys.stderr)
            return 1
        with Image.open(out) as committed:
            same = (committed.size == image.size and committed.mode == image.mode
                    and committed.tobytes() == image.tobytes())
        if not same:
            print(f"FAIL {out} does not match project.json. What to do: run "
                  "`python tools/social_preview.py` and commit the image.", file=sys.stderr)
            return 1
        print(f"social_preview: ok ({out.name} matches project.json)")
        return 0
    data = to_png(image)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.is_file() and out.read_bytes() == data:
        print(f"social_preview: {out.name} already current")
    else:
        out.write_bytes(data)
        print(f"social_preview: wrote {out} ({WIDTH}x{HEIGHT})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
