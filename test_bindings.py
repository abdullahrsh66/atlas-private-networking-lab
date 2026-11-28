import unittest

from check_bindings import evaluate


def endpoint(address="127.0.0.1", port=8000):
    return {"service": "sample", "address": address, "port": port}


class ListenerPolicyTests(unittest.TestCase):
    def test_ipv4_loopback(self):
        for address in ("127.0.0.1", "127.0.0.2"):
            self.assertEqual(evaluate(endpoint(address)), (True, "loopback"))

    def test_ipv6_loopback(self):
        self.assertTrue(evaluate(endpoint("::1"))[0])

    def test_wildcards_require_review(self):
        for address in ("0.0.0.0", "::"):
            self.assertEqual(evaluate(endpoint(address)), (False, "wildcard bind"))

    def test_lan_and_documentation_addresses_are_not_loopback(self):
        for address in ("10.0.0.10", "192.0.2.10", "2001:db8::10", "fd00::10"):
            self.assertFalse(evaluate(endpoint(address))[0])

    def test_hostnames_scopes_and_cidrs_are_outside_the_input_format(self):
        for address in ("localhost", "fe80::1%1", "127.0.0.0/8", None):
            with self.subTest(address=address), self.assertRaises(ValueError):
                evaluate(endpoint(address))

    def test_ports_require_valid_integers(self):
        for port in (0, 65536, True, "80"):
            with self.subTest(port=port), self.assertRaises(ValueError):
                evaluate(endpoint(port=port))

    def test_reject_incomplete_or_ambiguous_records(self):
        for row in ([], {"service": "sample"}, {**endpoint(), "extra": 1},
                    {**endpoint(), "service": ""}):
            with self.assertRaises(ValueError):
                evaluate(row)

    def test_mapped_addresses_require_review(self):
        self.assertFalse(evaluate(endpoint("::ffff:127.0.0.1"))[0])


if __name__ == "__main__":
    unittest.main()
