import sqlite3
import unittest
from datetime import datetime
from unittest.mock import patch

from app import app


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT);
            CREATE TABLE transactions (
                id INTEGER PRIMARY KEY, kind TEXT, amount TEXT, message TEXT,
                created_at TEXT, from_id INTEGER, to_id INTEGER
            );
            INSERT INTO users VALUES (1, 'sender'), (2, 'recipient'), (3, 'another-student');
            INSERT INTO transactions VALUES (1, 'transfer', '2.50', 'Lunch', '2026-12-01 12:00:00', 1, 2);
        """)

    def query_receipts(self, sql, params):
        rows = [dict(row) for row in self.db.execute(sql.replace("%s", "?"), params)]
        for row in rows:
            row["created_at"] = datetime.fromisoformat(row["created_at"])
        return rows

    def receipt_for(self, user_id):
        with app.test_client() as client:
            with client.session_transaction() as session:
                session["user_id"] = user_id
            with patch("app.query", side_effect=self.query_receipts):
                return client.get("/api/receipt/1")

    def test_sender_can_read_receipt(self):
        response = self.receipt_for(1)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["sender"], "sender")

    def test_recipient_can_read_receipt(self):
        response = self.receipt_for(2)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["receiver"], "recipient")

    def test_unrelated_student_cannot_read_receipt(self):
        response = self.receipt_for(3)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json, {"error": "not found"})
