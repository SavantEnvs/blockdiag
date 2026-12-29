#!/opt/toolchains/python/venv/bin/python
"""Atheris harness: blockdiag's rc/config + fontmap file (INI) via the CLI's own option and
fontmap handling: Options.parse(['-c', rc, diagram]) reads the [blockdiag] section, and
create_fontmap() parses the same file as a fontmap ([fontmap]/[fontalias] sections)."""
import configparser
import os
import sys
import tempfile

import atheris

with atheris.instrument_imports(include=["blockdiag", "funcparserlib"]):
    import blockdiag
    from blockdiag.utils.bootstrap import Options, create_fontmap


def TestOneInput(data):
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return -1
    fd, path = tempfile.mkstemp(suffix=".rc", dir=os.environ.get("TMPDIR") or "/tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        try:
            options = Options(blockdiag).parse(["-c", path, "input.diag"])
        except (configparser.Error, RuntimeError):
            # configparser.Error: malformed INI; RuntimeError: documented "not found" errors
            return -1
        try:
            create_fontmap(options)
        except (configparser.Error, RuntimeError):
            return -1
    finally:
        os.unlink(path)
    return 0


def main():
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
