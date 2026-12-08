import unittest
from unittest.mock import patch

from app import app


class TopUpTests(unittest.TestCase):
    def submit_topup(self, role):
        token = "fixture-token"
        with app.test_client() as client:
            with client.session_transaction() as session:
                session.update(user_id=1, role=role, csrf_token=token)
            return client.post(
                "/topup",
                data={"username": "student", "amount": "5.00", "csrf_token": token},
            )

    @patch("app.credit_card")
    def test_student_cannot_top_up(self, credit_card):
        response = self.submit_topup("student")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/login")
        credit_card.assert_not_called()
