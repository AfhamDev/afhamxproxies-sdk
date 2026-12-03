import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
import afhamxproxies


class TestAfhamXProxiesSDK(unittest.TestCase):
    def test_client_env_and_rotation(self):
        prev = os.environ.get("AFHAMXPROXIES_API_KEY")
        os.environ["AFHAMXPROXIES_API_KEY"] = "test_key_123"
        try:
            with afhamxproxies.AfhamXProxies(pool="resi", country="us", state="new_york", session_id="s1") as c:
                self.assertEqual(
                    c.proxy_url(),
                    "http://customer-resi-country-us-state-new_york-sessid_s1-hold30m:test_key_123@direct.afhamxproxies.xyz:14680",
                )
                old_sid = c.session_id
                new_sid = c.rotate_session()
                self.assertNotEqual(old_sid, new_sid)
                pw = c.playwright_proxy(country="gb", state="", city="london")
                self.assertIn("customer-resi-country-gb-city-london", pw["username"])
        finally:
            if prev is None:
                os.environ.pop("AFHAMXPROXIES_API_KEY", None)
            else:
                os.environ["AFHAMXPROXIES_API_KEY"] = prev

    def test_missing_key_raises(self):
        prev = os.environ.pop("AFHAMXPROXIES_API_KEY", None)
        prev_alt = os.environ.pop("AFHAMX_API_KEY", None)
        try:
            with self.assertRaises(ValueError):
                afhamxproxies.AfhamXProxies()
        finally:
            if prev is not None:
                os.environ["AFHAMXPROXIES_API_KEY"] = prev
            if prev_alt is not None:
                os.environ["AFHAMX_API_KEY"] = prev_alt

    def test_sticky_and_session_pool(self):
        client = afhamxproxies.AfhamXProxies(api_key="test_key_123", pool="mobile", country="pk")
        with client.sticky(country="tr", hold="15m") as s:
            self.assertIn("customer-mobile-country-tr-sessid_", s.username())
            self.assertIn("-hold15m", s.username())
            self.assertIn("http", s.proxies)
            old_sid = s.session_id
            new_sid = s.rotate_session()
            self.assertNotEqual(old_sid, new_sid)
        pool = afhamxproxies.SessionPool(client, size=3, country="de")
        self.assertEqual(len(pool.slots), 3)
        idx, slot = pool.next_slot()
        self.assertEqual(idx, 0)
        self.assertIn("customer-mobile-country-de-sessid_", slot.username())


if __name__ == "__main__":
    unittest.main()
