"""Preview Lab 1 aliases. --create saves missing definitions for manual review."""

import re
import argparse, sys, http.client
from pathlib import Path
from client import api_client

PORTS = {
    "HTTPS": (443, "Secure web management"),
    "HTTP": (80, "Web traffic"),
    "DNS": (53, "DNS queries"),
    "NTP": (123, "Time synchronization"),
    "SSH": (22, "Secure shell"),
    "RDP": (3389, "Remote desktop"),
    "SYSLOG": (514, "Syslog over UDP"),
    "LDAPS": (636, "LDAP over TLS"),
    "SNMP": (161, "SNMP queries"),
    "MODBUS": (502, "Modbus TCP"),
    "OPCUA": (4840, "OPC UA"),
    "MQTT": (1883, "MQTT"),
    "MQTTS": (8883, "MQTT over TLS"),
    "S7": (102, "Siemens S7"),
    "ENIP": (44818, "EtherNet/IP messaging"),
}


def inventory(call):
    result = call("search_item?current=1&rowCount=-1")
    rows = result.get("rows")
    if (
        not isinstance(rows, list)
        or not rows
        or len(rows) != int(result.get("total", -1))
    ):
        raise ValueError("Incomplete or empty alias inventory. Check permissions.")
    items = {r["name"].casefold(): r for r in rows}
    if len(items) != len(rows):
        raise ValueError("Duplicate alias names. Review the GUI.")
    return items


HOSTS = {
    "HOST_PLC01": "10.10.20.101",
    "HOST_PLC02": "10.10.20.102",
    "HOST_SCADA": "10.10.20.20",
    "HOST_HMI": "10.10.20.30",
    "HOST_EWS": "10.10.20.10",
}
NETS = {
    "NET_IT": "10.10.10.0/24",
    "NET_OT": "10.10.20.0/24",
    "NET_DMZ": "10.10.30.0/24",
}
GROUPS = {
    "GRP_OT_PLC": ("networkgroup", ["HOST_PLC01", "HOST_PLC02"], "OT controllers"),
    "GRP_OT_SYSTEMS": (
        "networkgroup",
        ["HOST_SCADA", "HOST_HMI", "HOST_EWS"],
        "OT supervisory and engineering systems",
    ),
    "GRP_INTERNAL_NETS": ("networkgroup", list(NETS), "IT, OT and DMZ networks"),
    "GRP_WEB_PORTS": ("port", ["HTTP", "HTTPS"], "Web ports"),
    "GRP_ADMIN_PORTS": ("port", ["SSH", "RDP"], "Remote administration ports"),
    "GRP_OT_PORTS": (
        "port",
        ["MODBUS", "OPCUA", "S7", "ENIP"],
        "Industrial protocol ports",
    ),
    "GRP_IOT_PORTS": ("port", ["MQTT", "MQTTS"], "MQTT ports"),
}


def matches(items, name, kind, values):
    row = items.get(name.casefold(), {})
    content = row.get("content", "")
    actual = (
        [str(v).strip() for v in content]
        if isinstance(content, list)
        else re.split(r"[,\s]+", str(content).strip())
    )
    return (
        row.get("name") == name
        and str(row.get("enabled")) in ("1", "True")
        and str(row.get("type", "")).lower().replace("(s)", "").replace(" ", "") == kind
        and sorted(actual) == sorted(values)
    )


HOSTS.update(HOST_MGMT_PC="10.10.10.2", HOST_JUMP_SERVER="10.10.30.10")


def definitions():
    for k, v in NETS.items():
        yield k, "network", [v], k[4:] + " subnet"
    yield "NET_RFC1918", "network", [
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
    ], "Private IPv4 ranges"
    for k, v in HOSTS.items():
        yield k, "host", [v], k[5:].replace("_", " ")
    for k, (port, desc) in PORTS.items():
        yield "PORT_" + k, "port", [str(port)], desc
    for name, (kind, keys, desc) in GROUPS.items():
        values = [str(PORTS[k][0]) for k in keys] if kind == "port" else keys
        yield name, kind, values, desc


def plan(items):
    missing = []
    conflicts = []
    for name, kind, values, desc in definitions():
        if name.casefold() not in items:
            missing.append(
                dict(
                    name=name,
                    enabled="1",
                    type=kind,
                    content="\n".join(values),
                    description=desc,
                )
            )
        elif not matches(items, name, kind, values):
            conflicts.append(name)
    if conflicts:
        raise ValueError(
            "Conflicting aliases (check type, case, enabled and values): "
            + ", ".join(conflicts)
        )
    return missing


def run(call, create):
    missing = plan(inventory(call))
    total = len(list(definitions()))
    for item in missing:
        print("Missing", item["name"], ", ".join(item["content"].splitlines()))
    print(f"{total-len(missing)} matching, {len(missing)} missing, 0 conflicts")
    if not create:
        print("Preview only. No changes.")
        return
    for item in missing:
        print("Saving", item["name"], flush=True)
        result = call("add_item", {"alias": item})
        if result.get("result") != "saved":
            raise RuntimeError(
                "Save not confirmed for "
                + item["name"]
                + ". Review the alias type and content."
            )
    if plan(inventory(call)):
        raise RuntimeError("Read-back did not confirm all aliases.")
    print(
        "All aliases verified. Review pending changes in Firewall > Aliases before Apply."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("credentials", type=Path, help="Local OPNsense API key file")
    p.add_argument(
        "--create", action="store_true", help="Save missing aliases, without applying"
    )
    args = p.parse_args()
    try:
        api = api_client(args.credentials)
        run(lambda path, body=None: api("alias/" + path, body), args.create)
    except (
        OSError,
        ValueError,
        RuntimeError,
        KeyError,
        TypeError,
        AttributeError,
        http.client.HTTPException,
    ) as exc:
        print("Stopped.", exc, file=sys.stderr)
        if args.create:
            print(
                "Earlier saves may remain pending. Preview again before retrying.",
                file=sys.stderr,
            )
        sys.exit(1)
