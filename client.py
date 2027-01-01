"""Direct, certificate-pinned HTTPS for the isolated Lab 1 firewall."""

import os, ssl, base64, json, hashlib, http.client

HOST = "10.10.10.1"


def pin():
    value = os.getenv("OPNSENSE_SHA256", "").replace(":", "")
    if len("".join(value.split())) != 64:
        raise ValueError(
            "Set OPNSENSE_SHA256 from the trusted VM console (64 hex digits)."
        )
    return bytes.fromhex(value)


def api_client(path):
    expected = pin()
    data = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        k, sep, v = line.partition("=")
        if sep:
            data[k.strip()] = v.strip().strip('"')
    if not all(data.get(k) for k in ("key", "secret")):
        raise ValueError("Select the OPNsense API file containing key= and secret=.")
    token = base64.b64encode((data["key"] + ":" + data["secret"]).encode()).decode()
    # Self-signed lab certificate. Authenticate the exact peer certificate on
    # every connection before sending any HTTP request. No proxies or redirects.
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    def call(endpoint, body=None):
        conn = http.client.HTTPSConnection(HOST, timeout=15, context=ctx)
        try:
            conn.connect()
            conn.auto_open = False
            cert = conn.sock.getpeercert(binary_form=True)
            if hashlib.sha256(cert).digest() != expected:
                raise ValueError(
                    "Certificate mismatch. Check HTTPS SHA256 on the VM console. No credentials sent on this connection."
                )
            headers = {"Authorization": "Basic " + token, "Accept": "application/json"}
            if body is not None:
                headers["Content-Type"] = "application/json"
            conn.request(
                "GET" if body is None else "POST",
                "/api/firewall/" + endpoint,
                None if body is None else json.dumps(body),
                headers,
            )
            res = conn.getresponse()
            if res.status != 200:
                hints = {
                    400: "Request rejected. Check API request format.",
                    401: "Check the API credentials file.",
                    403: (
                        "Check Firewall: Aliases and Alias: Edit."
                        if endpoint.startswith("alias/")
                        else "Check Firewall: Rules [new]."
                    ),
                    404: "Check API path and OPNsense version.",
                }
                hint = hints.get(res.status, "Check OPNsense logs.")
                if res.status == 400 and b"Invalid JSON syntax" in res.read(4096):
                    hint = "OPNsense reported invalid JSON syntax."
                raise RuntimeError(f"HTTP {res.status} for {endpoint}. {hint}")
            obj = json.loads(res.read())
            if not isinstance(obj, dict):
                raise ValueError("Unexpected API response.")
            return obj
        finally:
            conn.close()

    return call
