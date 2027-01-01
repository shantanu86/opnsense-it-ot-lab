"""List automatic and custom firewall rules without writes."""

import argparse, sys, json, http.client
from pathlib import Path
from client import api_client


def report(obj):
    rows = obj.get("rows")
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ValueError("Unexpected search response. No rules confirmed.")
    print("API rule rows:", len(rows), "of", obj.get("total", "unknown"))
    fields = (
        "enabled",
        "sequence",
        "interface",
        "direction",
        "action",
        "quick",
        "ipprotocol",
        "protocol",
        "source_net",
        "destination_net",
        "destination_port",
        "description",
    )
    for n, row in enumerate(rows, 1):
        print(n, json.dumps({k: row[k] for k in fields if k in row}, ensure_ascii=True))
    if not rows or str(obj.get("total")) != str(len(rows)):
        print("Empty or incomplete result. Check the GUI.")
    print("Compare with Firewall > Rules, including automatic rules. No changes made.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("credentials", type=Path)
    try:
        report(
            api_client(parser.parse_args().credentials)(
                "filter/search_rule?current=1&rowCount=-1"
            )
        )
    except (OSError, ValueError, RuntimeError, http.client.HTTPException) as exc:
        sys.exit("Stopped. " + str(exc))
