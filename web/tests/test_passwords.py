import hashlib
import unittest
from unittest.mock import patch

from app import app, hash_password, password_matches, wrap_legacy_password


class PasswordTests(unittest.TestCase):
    def test_password_hashes_use_different_salts(self):
        first = hash_password("test password")
        second = hash_password("test password")

        self.assertTrue(first.startswith("scrypt:"))
        self.assertNotEqual(first, second)
        self.assertTrue(password_matches(first, "test password"))
        self.assertFalse(password_matches(first, "wrong password"))

    @patch("app.query")
    def test_migration_protects_existing_hashes(self, query):
        digest = hashlib.md5(b"old test password", usedforsecurity=False).hexdigest()
        query.side_effect = [[{"id": 1, "password": digest}], []]

        result = app.test_cli_runner().invoke(args=["upgrade-password-hashes"])

        self.assertEqual(result.exit_code, 0, result.output)
        statement, parameters = query.call_args.args
        self.assertIn("WHERE id = %s AND password = %s", statement)
        upgraded_hash, account_id, previous_hash = parameters
        self.assertEqual((account_id, previous_hash), (1, digest))
        self.assertFalse(password_matches(digest, "old test password"))
        self.assertTrue(password_matches(upgraded_hash, "old test password"))

    @patch("app.log")
    @patch("app.query")
    def test_legacy_account_gets_a_direct_hash_after_login(self, query, _log):
        digest = hashlib.md5(b"old test password", usedforsecurity=False).hexdigest()
        stored_hash = wrap_legacy_password(digest)
        query.side_effect = [[{"id": 1, "username": "student", "role": "student", "password": stored_hash}], []]

        with app.test_client() as client:
            result = client.post("/login", data={"username": "student", "password": "old test password"})
            self.assertEqual(result.status_code, 302)
            with client.session_transaction() as session:
                self.assertEqual(session["user_id"], 1)

        updated_hash, account_id, previous_hash = query.call_args.args[1]
        self.assertTrue(updated_hash.startswith("scrypt:"))
        self.assertTrue(password_matches(updated_hash, "old test password"))
        self.assertEqual((account_id, previous_hash), (1, stored_hash))
