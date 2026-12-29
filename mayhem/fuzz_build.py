#!/opt/toolchains/python/venv/bin/python
"""Atheris harness: .diag text -> parser -> ScreenNodeBuilder (tree builder, attribute
validation, layout and edge routing)."""
import sys

import atheris

with atheris.instrument_imports(include=["blockdiag", "funcparserlib"]):
    from blockdiag.builder import ScreenNodeBuilder
    from blockdiag.parser import ParseException, parse_string
    from blockdiag.utils import images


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
        ScreenNodeBuilder.build(tree)
    except (AttributeError, RuntimeError, ValueError, OSError):
        # OSError: an icon/background image is unreadable (images.open is hermetic here)
        # the builder's documented errors: unknown/invalid attribute (AttributeError,
        # see tests/test_builder_errors.py) and duplicate/unknown definitions (RuntimeError), and an unknown color name
        # (webcolors' ValueError, not wrapped by blockdiag; the CLI reports any Exception as an error)
        return -1
    return 0


def main():
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
