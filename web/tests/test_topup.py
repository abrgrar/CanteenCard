import sqlite3
import unittest
from decimal import Decimal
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

    @patch("app.credit_card")
    def test_administrator_cannot_top_up(self, credit_card):
        response = self.submit_topup("admin")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/login")
        credit_card.assert_not_called()

    @patch("app.log")
    def test_cashier_top_up_updates_balance_and_writes_receipt(self, _log):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.row_factory = sqlite3.Row
        db.executescript("""
            CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, role TEXT, balance NUMERIC);
            CREATE TABLE transactions (kind TEXT, from_id INTEGER, to_id INTEGER, amount NUMERIC, message TEXT);
            INSERT INTO users VALUES (1, 'cashier', 'cashier', 0), (2, 'student', 'student', 20);
        """)

        def query(sql, params):
            values = tuple(str(value) if isinstance(value, Decimal) else value for value in params)
            return db.execute(sql.replace("%s", "?"), values).fetchall()

        with patch("app.query", side_effect=query):
            response = self.submit_topup("cashier")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/")
        self.assertEqual(db.execute("SELECT balance FROM users WHERE id = 2").fetchone()[0], 25)
        transactions = db.execute("SELECT kind, from_id, to_id, amount FROM transactions").fetchall()
        self.assertEqual([tuple(row) for row in transactions], [("topup", 1, 2, 5)])
