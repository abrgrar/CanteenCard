import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from app import LOGIN_ATTEMPT_LIMIT, app, login_retry_after


class LoginLimitTests(unittest.TestCase):
    @patch("app.login_attempts", {})
    @patch("app.login_window", None)
    @patch("app.monotonic", return_value=125.0)
    def test_limit_is_per_address_and_resets_next_window(self, clock):
        for _ in range(LOGIN_ATTEMPT_LIMIT):
            self.assertIsNone(login_retry_after("192.0.2.1"))

        self.assertEqual(login_retry_after("192.0.2.1"), 55)
        self.assertIsNone(login_retry_after("192.0.2.2"))

        clock.return_value = 180.0
        self.assertIsNone(login_retry_after("192.0.2.1"))

    @patch("app.login_attempts", {})
    @patch("app.login_window", None)
    @patch("app.monotonic", return_value=125.0)
    def test_concurrent_calls_share_the_same_limit(self, _clock):
        with ThreadPoolExecutor(max_workers=4) as threads:
            waits = list(threads.map(login_retry_after, ["192.0.2.1"] * (LOGIN_ATTEMPT_LIMIT + 4)))

        self.assertEqual(waits.count(None), LOGIN_ATTEMPT_LIMIT)
        self.assertEqual(waits.count(55), 4)

    @patch("app.query")
    @patch("app.login_retry_after", return_value=25)
    def test_blocked_submission_returns_retry_after_without_querying_users(self, check_limit, query):
        with app.test_client() as client:
            self.assertEqual(client.get("/login").status_code, 200)
            check_limit.assert_not_called()

            result = client.post("/login")

        self.assertEqual(result.status_code, 429)
        self.assertEqual(result.headers["Retry-After"], "25")
        query.assert_not_called()
