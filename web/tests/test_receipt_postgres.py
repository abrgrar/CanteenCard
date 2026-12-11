import os
import re
import unittest

from app import app


@unittest.skipUnless(
    os.environ.get("CANTEENCARD_TEST_POSTGRES") == "1",
    "Set CANTEENCARD_TEST_POSTGRES=1 with the seeded PostgreSQL test database",
)
class ReceiptPostgresTests(unittest.TestCase):
    def test_student_can_open_receipt_from_wallet(self):
        with app.test_client() as client:
            wallet = client.post(
                "/login",
                data={"username": "alice", "password": "alicepw"},
                follow_redirects=True,
            )
            self.assertEqual(wallet.status_code, 200)
            self.assertEqual(wallet.request.path, "/wallet")
            link = re.search(rb'href="(/api/receipt/\d+)"', wallet.data)
            self.assertIsNotNone(link, "Expected a seeded receipt link on the wallet page")

            receipt = client.get(link.group(1).decode())

        self.assertEqual(receipt.status_code, 200)
        self.assertIn("alice", (receipt.json["sender"], receipt.json["receiver"]))
