import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location(
    "livemcq", os.path.join(ROOT, "livemcq.py")
)
livemcq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(livemcq)


class AllowListTests(unittest.TestCase):
    def test_app_hosts(self):
        self.assertTrue(livemcq.is_allowed("https://app.livemcq.com/app"))
        self.assertTrue(livemcq.is_allowed("https://livemcq.com/"))

    def test_oauth_hosts(self):
        for uri in (
            "https://accounts.google.com/o/oauth2/v2/auth",
            "https://www.googleapis.com/oauth2/v3/userinfo",
            "https://challenges.cloudflare.com/turnstile/v0/api.js",
            "https://www.facebook.com/v19.0/dialog/oauth",
        ):
            self.assertTrue(livemcq.is_allowed(uri), uri)

    def test_https_only(self):
        self.assertFalse(livemcq.is_allowed("http://app.livemcq.com/app"))
        self.assertFalse(livemcq.is_allowed("http://accounts.google.com/"))

    def test_untrusted_hosts(self):
        self.assertFalse(livemcq.is_allowed("https://evil.example.com/"))
        self.assertFalse(
            livemcq.is_allowed("https://app.livemcq.com.evil.example/")
        )
        self.assertFalse(
            livemcq.is_allowed("https://accounts.google.com.evil.example/")
        )

    def test_local_schemes(self):
        self.assertTrue(livemcq.is_allowed("about:blank"))
        self.assertTrue(livemcq.is_allowed("data:text/html,hello"))
        self.assertTrue(livemcq.is_allowed("blob:https://app.livemcq.com/x"))

    def test_other_schemes(self):
        self.assertFalse(livemcq.is_allowed("javascript:alert(1)"))
        self.assertFalse(livemcq.is_allowed("file:///etc/passwd"))
        self.assertFalse(livemcq.is_allowed("livemcq://callback"))
        self.assertFalse(livemcq.is_allowed(""))


if __name__ == "__main__":
    unittest.main()
