import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


class WrapperImportTest(unittest.TestCase):
    @unittest.skipUnless(
        os.environ.get("RUN_GUI_TESTS") == "1", "needs GTK/WebKitGTK"
    )
    def test_wrapper_imports(self):
        import livemcq  # noqa: F401

        self.assertTrue(callable(livemcq.is_allowed))
        self.assertTrue(livemcq.APP_URL.startswith(("https://", "about:")))


if __name__ == "__main__":
    unittest.main()
