"""Check proposed TCP listener addresses against an explicit loopback-only policy."""
import argparse
import ipaddress
import json
import sys
from pathlib import Path


def evaluate(item):
    if not isinstance(item, dict) or set(item) != {"service", "address", "port"}:
        raise ValueError("Each listener needs service, address and port.")
    name, address, port = item["service"], item["address"], item["port"]
    if not isinstance(name, str) or not name.isascii() or not name.isprintable() or not name.strip():
        raise ValueError("Service name must be printable ASCII text.")
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("Port must be an integer from 1 through 65535.")
    if not isinstance(address, str) or "%" in address:
        raise ValueError("Use an unscoped, numeric bind address.")
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        raise ValueError("Expected a numeric IPv4 or IPv6 address.") from None
    if ip.is_unspecified:
        return False, "wildcard bind"
    if ip.version == 6 and ip.ipv4_mapped is not None:
        return False, "IPv4-mapped address outside this explicit policy"
    if ip.is_loopback:
        return True, "loopback"
    return False, "non-loopback interface"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path, help="JSON file of listener declarations")
    args = parser.parse_args(argv)
    try:
        rows = json.loads(args.inventory.read_text(encoding="utf-8"))
        if not isinstance(rows, list) or not rows:
            raise ValueError("Supply a nonempty list of listener declarations.")
        results = [(row, evaluate(row)) for row in rows]
    except (OSError, ValueError, UnicodeError) as exc:
        print(f"Invalid inventory: {exc}", file=sys.stderr)
        return 2
    for row, (passed, reason) in results:
        print(f"{'PASS' if passed else 'REVIEW'}  {row['service']}  "
              f"address={row['address']} port={row['port']}  ({reason})")
    return 0 if all(result[0] for _, result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
