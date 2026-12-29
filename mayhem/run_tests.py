#!/usr/bin/env python3
"""Run blockdiag's own unittest suite (plus known-answer checks) and print a RUNTESTS summary
line that mayhem/test.sh maps to CTRF. Run from /mayhem (some tests use repo-relative paths)."""
import sys
import types
import unittest

from blockdiag.builder import ScreenNodeBuilder
from blockdiag.drawer import DiagramDraw
from blockdiag.parser import parse_string
from blockdiag.utils.fontmap import FontMap

MODULES = [
    "test_parser", "test_builder", "test_builder_edge", "test_builder_errors",
    "test_builder_group", "test_builder_node", "test_builder_separate", "test_utils",
    "test_utils_fontmap", "test_imagedraw_textfolder", "test_boot_params", "test_command",
    "test_imagedraw_utils",
]
# tests/rst/* exercise the docutils directives; docutils is installed by the Dockerfile
RST_MODULES = ["rst.test_base_directives", "rst.test_blockdiag_directives"]
# test_app_cleans_up_images needs network access (urlopen of a remote image); *pdf* tests need
# reportlab, an optional dependency that is not installed (see also NETWORK_CASES below)
EXCLUDE = {"test_app_cleans_up_images"}


def install_nose_shim():
    """Upstream's tests do `from nose.tools import nottest`; nose is unmaintained and does not
    import on modern Python, so provide the one name they need."""
    nose = types.ModuleType("nose")
    tools = types.ModuleType("nose.tools")
    tools.nottest = lambda f: f
    nose.tools = tools
    sys.modules.setdefault("nose", nose)
    sys.modules.setdefault("nose.tools", tools)


# These need the network (the diagram/test fetches a remote image URL), so they cannot pass in the
# air-gapped image: node_icon.diag references http icons; ghostscript_not_found_test builds
# background_url_image.diag and expects the "Could not convert image" warning for a fetched URL.
NETWORK_CASES = ("node_icon.diag", "ghostscript_not_found_test")


def load_generate_diagram_tests():
    """test_generate_diagram.py is written for nose (generator tests and *_test functions that
    unittest does not collect), so run its functions by hand.
    Only the SVG cases run: the PNG/PDF cases are skipped by upstream itself unless $ALL_TESTS is
    set (PNG needs Pillow variants, PDF needs reportlab), and we leave $ALL_TESTS unset."""
    from blockdiag.tests import test_generate_diagram as g

    cases = []
    for gen in (g.test_generate, g.test_generate_with_separate):
        for item in gen():
            if isinstance(item, tuple):  # (function, *args); skipped cases are bare callables
                fn, args = item[0], item[1:]
                if any(str(a).endswith(NETWORK_CASES[0]) for a in args):
                    continue
                cases.append(unittest.FunctionTestCase(
                    lambda fn=fn, args=args: fn(*args),
                    description="%s[%s]" % (gen.__name__, ",".join(str(a) for a in args[1:3]))))
    for name in ("not_exist_font_config_option_test", "stdin_test", "ghostscript_not_found_test",
                 "svg_includes_source_code_tag_test", "svg_sanitizes_url_on_error_test"):
        if name not in NETWORK_CASES:
            cases.append(unittest.FunctionTestCase(getattr(g, name), description=name))
    return cases


class KnownAnswer(unittest.TestCase):
    def test_layout(self):
        d = ScreenNodeBuilder.build(parse_string("blockdiag { A -> B -> C; A -> D; }"))
        got = sorted((n.label, tuple(n.xy)) for n in d.nodes)
        self.assertEqual(got, [("A", (0, 0)), ("B", (1, 0)), ("C", (2, 0)), ("D", (1, 1))])

    def test_svg(self):
        d = ScreenNodeBuilder.build(parse_string('blockdiag { "Hello" -> World; }'))
        draw = DiagramDraw("SVG", d, fontmap=FontMap())
        draw.draw()
        svg = draw.save()
        self.assertIn("Hello", svg)
        self.assertIn("World", svg)


def flatten(suite):
    for t in suite:
        if isinstance(t, unittest.TestSuite):
            yield from flatten(t)
        else:
            yield t


def main():
    install_nose_shim()
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for m in MODULES:
        suite.addTests(loader.loadTestsFromName("blockdiag.tests." + m))
    for m in RST_MODULES:
        suite.addTests(loader.loadTestsFromName("blockdiag.tests." + m))
    suite.addTests(load_generate_diagram_tests())
    suite.addTests(loader.loadTestsFromTestCase(KnownAnswer))
    tests = [t for t in flatten(suite) if t.id().rsplit(".", 1)[-1] not in EXCLUDE
             and "pdf" not in t.id().lower()]
    res = unittest.TextTestRunner(verbosity=0, stream=sys.stderr).run(unittest.TestSuite(tests))
    failed = len(res.failures) + len(res.errors)
    skipped = len(res.skipped)
    passed = res.testsRun - failed - skipped
    print("RUNTESTS tests=%d passed=%d failed=%d skipped=%d" % (res.testsRun, passed, failed, skipped))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
