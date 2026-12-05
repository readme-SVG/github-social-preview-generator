import unittest
from pathlib import Path

from server import ROOT_DIR, is_public_path


class PublicPathTests(unittest.TestCase):
    def test_allows_regular_application_assets(self):
        asset = ROOT_DIR / "assets" / "js" / "app.js"
        self.assertTrue(is_public_path("/assets/js/app.js?cache=1", asset))

    def test_rejects_hidden_paths_and_encoded_traversal(self):
        for path in ("/.git/config", "/%2egit/config", "/assets/../.git/config"):
            self.assertFalse(is_public_path(path, ROOT_DIR / ".git" / "config"))

    def test_rejects_paths_outside_the_application_root(self):
        self.assertFalse(is_public_path("/outside.txt", Path("/tmp/outside.txt")))


if __name__ == "__main__":
    unittest.main()
