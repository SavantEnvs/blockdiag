#!/opt/toolchains/python/venv/bin/python
"""Atheris harness: blockdiag .diag text -> parser (tokenizer + grammar)."""
import sys

import atheris

with atheris.instrument_imports(include=["blockdiag", "funcparserlib"]):
    from blockdiag.parser import ParseException, parse_string


def TestOneInput(data):
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return -1
    try:
        parse_string(text)
    except ParseException:
        # parse_string's documented failure mode for malformed diagrams
        return -1
    return 0


def main():
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
