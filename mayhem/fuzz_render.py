#!/opt/toolchains/python/venv/bin/python
"""Atheris harness: .diag text -> parser -> builder -> DiagramDraw(SVG).draw()/save().

SVG only: PNG rendering needs Pillow < 10 (ImageDraw.textsize / Image.ANTIALIAS were removed),
so upstream's PNG path fails on every diagram with text under any installable Pillow.
"""
import io
import sys

import atheris

with atheris.instrument_imports(include=["blockdiag", "funcparserlib"]):
    from blockdiag.builder import ScreenNodeBuilder
    from blockdiag.drawer import DiagramDraw
    from blockdiag.parser import ParseException, parse_string
    from blockdiag.utils import images
    from blockdiag.utils.fontmap import FontMap


def _hermetic_open(url, mode="Pillow"):
    """Hermetic images.open: the input's icon/background values are never fetched (http/https
    URLs) or read from disk (arbitrary local paths); only in-memory images pass through."""
    from PIL import Image

    if hasattr(url, "read") or isinstance(url, Image.Image):
        return _orig_open(url, mode)
    raise OSError("image access disabled in the harness: %r" % (url,))


_orig_open = images.open
images.open = _hermetic_open


def TestOneInput(data):
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return -1
    try:
        tree = parse_string(text)
    except ParseException:
        return -1
    try:
        diagram = ScreenNodeBuilder.build(tree)
    except (AttributeError, RuntimeError, ValueError, OSError):
        return -1
    # fresh FontMap and output buffer per input; no state is kept between inputs
    try:
        draw = DiagramDraw("SVG", diagram, fontmap=FontMap(), code=text)
        draw.draw()
        out = draw.save()
    except UnicodeEncodeError:
        # no TrueType font in the image: PIL's default font is latin-1 only; the CLI catches this
        # exact error ("check your font settings", utils/bootstrap.py Application.run)
        return -1
    except OSError:
        # images.open is hermetic here and raises OSError for every icon/background path or URL
        # (the CLI reports an unreadable image as an error).
        return -1
    assert out
    return 0


def main():
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
