import unittest
from datetime import datetime, timedelta, timezone
from service import UrlShortenerService


class TestUrlShortener(unittest.TestCase):
    def test_base62_custom_alias_clicks_and_expiry(self):
        svc = UrlShortenerService()
        t0 = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
        s = svc.shorten("https://example.com/docs", ttl_seconds=60, now=t0)
        self.assertEqual(svc.resolve(s.short_code, now=t0), "https://example.com/docs")
        self.assertEqual(svc.get_clicks(s.short_code), 1)

        with self.assertRaises(TimeoutError):
            svc.resolve(s.short_code, now=t0 + timedelta(seconds=61))

        svc.shorten("https://example.com/a", custom_alias="my-link")
        with self.assertRaises(ValueError):
            svc.shorten("https://example.com/b", custom_alias="my-link")


if __name__ == "__main__":
    unittest.main()
