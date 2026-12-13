import os
import secrets
import unittest
from unittest.mock import patch

from app import JWT_SECRET, app, make_jwt, signing_key, verify_jwt


class SigningKeyTests(unittest.TestCase):
    @patch.dict(os.environ, clear=True)
    def test_new_defaults_are_random_and_independent(self):
        self.assertNotEqual(signing_key("JWT_SECRET"), signing_key("JWT_SECRET"))
        self.assertNotEqual(app.secret_key, JWT_SECRET)

    @patch.dict(os.environ, {"JWT_SECRET": "short"})
    def test_rejects_short_override(self):
        with self.assertRaises(ValueError):
            signing_key("JWT_SECRET")

    def test_rotating_jwt_key_invalidates_previous_token(self):
        identity = {"user_id": 4, "role": "student"}
        token = make_jwt(identity)
        self.assertEqual(verify_jwt(token), identity)
        with patch("app.JWT_SECRET", secrets.token_urlsafe(32)):
            self.assertIsNone(verify_jwt(token))
