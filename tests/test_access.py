import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from access import AuthorizationError, authorize


class AccessTest(unittest.TestCase):
    def test_admin_can_write_and_reader_can_query(self):
        roles = {"ou_admin": "admin", "ou_reader": "reader"}

        self.assertEqual("admin", authorize("ou_admin", "confirm", roles))
        self.assertEqual("reader", authorize("ou_reader", "query", roles))

    def test_reader_cannot_write_and_unknown_user_is_denied(self):
        roles = {"ou_reader": "reader"}

        with self.assertRaises(AuthorizationError):
            authorize("ou_reader", "reverse", roles)
        with self.assertRaises(AuthorizationError):
            authorize("ou_unknown", "query", roles)


if __name__ == "__main__":
    unittest.main()
