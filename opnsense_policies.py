"""OPNsense Lab 1. First IPv4 LAN segmentation rules only.
Default is read-only. --deploy previews, requests confirmation, saves, orders,
applies, and checks configuration. A 120s client-side timer requests undo
unless KEEP is entered. Keep PowerShell running. Undo requires API access.
Use --undo RECEIPT to remove just this run's unchanged rules.
No state flush, no changes to aliases or default permits. Use on this lab only.
"""

import time, threading, uuid
import argparse, sys, json
from pathlib import Path
from client import api_client

BASE = "Default allow LAN to any rule"
TARGETS = {
    "LAB1 FW003 Block IT to OT": "NET_OT",
    "LAB1 FW005 Block IT to DMZ": "NET_DMZ",
}
NETS = {
    "NET_IT": "10.10.10.0/24",
    "NET_OT": "10.10.20.0/24",
    "NET_DMZ": "10.10.30.0/24",
}


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def rows(api, endpoint):
    obj = api(endpoint + "?current=1&rowCount=-1")
    result = obj.get("rows")
    require(
        isinstance(result, list)
        and result
        and str(len(result)) == str(obj.get("total")),
        "Incomplete inventory for " + endpoint,
    )
    return result


def uid(value):
    return str(uuid.UUID(str(value)))


def spec(name):
    return dict(
        enabled="1",
        interface="lan",
        direction="in",
        quick="1",
        action="block",
        ipprotocol="inet",
        protocol="any",
        source_net="NET_IT",
        destination_net=TARGETS[name],
        log="1",
        description=name,
    )


def matches(row, name):
    for k, v in spec(name).items():
        if str(row.get(k)) != v:
            return False
    return all(
        str(row.get(k, "")) in ("", "0", "False", "None")
        for k in ("source_not", "destination_not", "floating")
    ) and all(
        row.get(k) in (None, "", "any")
        for k in ("source_port", "destination_port", "schedule")
    )


def scan(api):
    records = rows(api, "filter/search_rule")
    lan = [
        r
        for r in records
        if r.get("interface") == "lan" and r.get("sequence") is not None
    ]
    base = [r for r in lan if r.get("description") == BASE]
    require(
        len(base) == 1
        and all(
            str(base[0].get(k)) == v
            for k, v in dict(
                enabled="1",
                action="pass",
                ipprotocol="inet",
                source_net="lan",
                destination_net="any",
                direction="in",
                quick="1",
            ).items()
        ),
        "Unexpected default LAN rule. Review Firewall > Rules.",
    )
    anchor = base[0]
    uid(anchor.get("uuid"))
    require(
        any(
            r.get("description") == "anti-lockout rule"
            and str(r.get("destination_port")) == "443"
            and r.get("action") == "pass"
            and str(r.get("enabled")) == "1"
            and str(r.get("interface")).lower() == "lan"
            for r in records
        ),
        "LAN HTTPS anti-lockout rule missing.",
    )
    found = {}
    for r in records:
        name = r.get("description", "")
        if name in TARGETS:
            require(
                name not in found and r in lan and matches(r, name),
                "Duplicate or different rule: " + name,
            )
            require(
                int(r["sequence"]) < int(anchor["sequence"]),
                name + " is below the default permit.",
            )
            found[name] = uid(r["uuid"])
        elif r in lan:
            require(
                name in (BASE, "Default allow LAN IPv6 to any rule"),
                "Other LAN rule detected. Review order first.",
            )
    return records, anchor, found


def preflight(api):
    aliases = rows(api, "alias/search_item")
    for key, value in NETS.items():
        a = [r for r in aliases if r.get("name") == key]
        require(
            len(a) == 1
            and str(a[0].get("enabled")) == "1"
            and a[0].get("content") in (value, [value])
            and a[0].get("type") in ("network", "Network(s)"),
            "Verify alias " + key,
        )
    return scan(api)


def apply(api):
    response = api("filter/apply", {})
    require(
        str(response.get("status", "")).strip().lower()
        in ("ok", "done", "success", "saved"),
        "Apply status uncertain. Check Firewall > Rules and Live View.",
    )


def undo(api, created):
    require(
        isinstance(created, dict) and created and set(created) <= set(TARGETS),
        "Invalid or empty receipt.",
    )
    records = rows(api, "filter/search_rule")
    remove = []
    for name, value in created.items():
        key = uid(value)
        hit = [r for r in records if r.get("uuid") == key]
        if hit:
            require(
                len(hit) == 1
                and hit[0].get("description") == name
                and matches(hit[0], name),
                "Changed rule. Review manually: " + name,
            )
            remove.append(key)
    for key in remove:
        require(
            api("filter/del_rule/" + key, {}).get("result") == "deleted",
            "Deletion not confirmed.",
        )
    if remove:
        apply(api)
    print("Removed", len(remove), "lab rules. Check active rules in the GUI.")


def confirm():
    if sys.platform == "win32":
        import msvcrt

        print(
            "Test a fresh dashboard login. Type KEEP then Enter within 120s or Enter alone to undo.",
            flush=True,
        )
        end = time.monotonic() + 120
        line = ""
        while time.monotonic() < end:
            if not msvcrt.kbhit():
                time.sleep(0.1)
                continue
            ch = msvcrt.getwch()
            if ch in ("\r", "\n"):
                print()
                return line == "KEEP"
            if ch == "\b":
                line = line[:-1]
            elif ch.isprintable():
                line += ch
            print("\r" + line + "  ", end="", flush=True)
        return False
    answer = []

    def read():
        try:
            answer.append(
                input(
                    "Test a fresh dashboard login. Type KEEP within 120s or Enter to undo: "
                ).strip()
            )
        except EOFError:
            pass

    worker = threading.Thread(target=read, daemon=True)
    worker.start()
    worker.join(120)
    return answer == ["KEEP"]


def run(api, deploy):
    records, anchor, found = preflight(api)
    missing = [n for n in TARGETS if n not in found]
    for n, target in TARGETS.items():
        print(
            "ADD" if n in missing else "EXISTS",
            n,
            "| LAN in IPv4 NET_IT ->",
            target,
            "all protocols, logged",
        )
    if not missing:
        print(
            "Both definitions are present above the LAN permit. Verify runtime traffic separately."
        )
        return
    if not deploy:
        print("Preview only. No writes.")
        return
    print(
        "Apply reloads the firewall. Finish unrelated pending edits first. Keep the console available."
    )
    if input("Type DEPLOY to proceed: ").strip() != "DEPLOY":
        return
    records, anchor, again = preflight(api)
    require(again == found, "Configuration changed. Preview again.")
    folder = Path("lab1-" + time.strftime("%Y%m%d-%H%M%S"))
    folder.mkdir()
    (folder / "before.json").write_text(json.dumps(records, indent=2), encoding="utf8")
    receipt = folder / "created.json"
    print("Local inventory only, not a full backup. Undo receipt:", receipt, flush=True)
    created = {}
    kept = False
    try:
        seq = max(
            int(r["sequence"]) for r in records if str(r.get("sequence", "")).isdigit()
        )
        for i, name in enumerate(missing, 1):
            print("Saving", name, flush=True)
            result = api(
                "filter/add_rule",
                {"rule": dict(spec(name), sequence=str(seq + 10 * i))},
            )
            require(result.get("result") == "saved", "Save not confirmed: " + name)
            created[name] = uid(result.get("uuid"))
            receipt.write_text(json.dumps(created, indent=2), encoding="utf8")
        for key in created.values():
            response = api(
                "filter/move_rule_before/" + key + "/" + uid(anchor["uuid"]), {}
            )
            require(
                response.get("status") == "ok" or response.get("result") == "saved",
                "Move not confirmed.",
            )

        def verify():
            require(scan(api)[2] == {**found, **created}, "Rule verification failed.")

        verify()
        apply(api)
        verify()
        print(
            "API reachable. Both blocks precede the IPv4 permit. Local confirmation timer starts now."
        )
        if confirm():
            kept = True
            print("Kept. To undo: py .\\opnsense_policies.py $key --undo", receipt)
            return
    except BaseException:
        print(
            "Review pending changes in Firewall > Rules, especially after any network error."
        )
        raise
    finally:
        if created and not kept:
            print("Attempting to remove only rules created during this run.")
            undo(api, created)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("credentials", type=Path)
    opt = p.add_mutually_exclusive_group()
    opt.add_argument("--deploy", action="store_true")
    opt.add_argument("--undo", type=Path, metavar="RECEIPT")
    args = p.parse_args()
    try:
        api = api_client(args.credentials)
        if args.undo:
            undo(api, json.loads(args.undo.read_text(encoding="utf8")))
        else:
            run(api, args.deploy)
    except (Exception, KeyboardInterrupt) as exc:
        sys.exit(
            "Stopped. "
            + str(exc)
            + " Check the GUI before retrying. If needed remove LAB1 FW003/FW005 manually."
        )
