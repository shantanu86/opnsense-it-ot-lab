import opnsense_policies as m, uuid, os, tempfile
from unittest.mock import patch


def exercise(keep):

    anchor = dict(
        enabled="1",
        uuid=str(uuid.uuid4()),
        interface="lan",
        direction="in",
        quick="1",
        action="pass",
        ipprotocol="inet",
        source_net="lan",
        destination_net="any",
        description=m.BASE,
        sequence="1",
    )
    rules = [
        dict(
            enabled="1",
            interface="LAN",
            action="pass",
            description="anti-lockout rule",
            destination_port="443",
        ),
        anchor,
    ]
    aliases = [
        dict(name=k, type="network", enabled="1", content=v) for k, v in m.NETS.items()
    ]

    def api(path, body=None):
        if body is None:
            a = aliases if path.startswith("alias/") else rules
            return dict(rows=a, total=len(a))
        if "add_rule" in path:
            uid = str(uuid.uuid4())
            rules.append(dict(body["rule"], uuid=uid))
            return dict(uuid=uid, result="saved")
        if "move_rule_before" in path:
            uid, target = path.split("/")[-2:]
            assert target == anchor["uuid"]
            r = next(r for r in rules if r.get("uuid") == uid)
            r["sequence"] = anchor["sequence"]
            anchor["sequence"] = str(int(anchor["sequence"]) + 10)
            return dict(status="ok")
        if "del_rule" in path:
            rules.remove(next(r for r in rules if r.get("uuid") == path.split("/")[-1]))
            return dict(result="deleted")
        assert path == "filter/apply"
        return dict(status="OK")

    m.run(api, False)
    assert len(rules) == 2
    with patch("builtins.input", return_value="DEPLOY"), patch.object(
        m, "confirm", return_value=keep
    ):
        m.run(api, True)
        if keep:
            m.run(api, True)
            assert len(rules) == 4
            m.undo(
                api, m.json.loads(next(m.Path(".").glob("*/created.json")).read_text())
            )
        assert rules == [rules[0], anchor]


import unittest, contextlib, io
import opnsense_aliases as aliases
import client


class Lab(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        stack.enter_context(
            contextlib.chdir(stack.enter_context(tempfile.TemporaryDirectory()))
        )

    def test_deploy_repeat_and_undo(self):
        exercise(True)

    def test_no_confirmation(self):
        exercise(False)

    def test_conflict(self):
        with self.assertRaises(ValueError):
            aliases.plan(
                {
                    "net_it": {
                        "name": "NET_IT",
                        "content": "0.0.0.0/0",
                        "type": "network",
                        "enabled": "1",
                    }
                }
            )

    def test_alias_lifecycle(self):
        items = [dict(name="bogons")]

        def call(endpoint, body=None):
            if body is None:
                return dict(rows=items, total=len(items))
            self.assertEqual(endpoint, "add_item")
            items.append(body["alias"])
            return dict(result="saved")

        aliases.run(call, False)
        self.assertEqual(len(items), 1)
        aliases.run(call, True)
        aliases.run(call, True)
        self.assertEqual(len(items), 34)
        self.assertEqual(
            next(
                i["content"].splitlines()
                for i in items
                if i["name"] == "GRP_INTERNAL_NETS"
            ),
            list(m.NETS),
        )

    def test_partial_response(self):
        with self.assertRaises(ValueError):
            aliases.inventory(lambda _: dict(rows=[{"name": "bogons"}], total=2))

    def test_bad_certificate(self):
        file = m.Path("temporary.key")
        file.write_text("key=dummy\nsecret=example")
        with patch.dict(os.environ, OPNSENSE_SHA256="00" * 32), patch(
            "client.http.client.HTTPSConnection"
        ) as conn:
            conn.return_value.sock.getpeercert.return_value = b"different"
            with self.assertRaisesRegex(ValueError, "Certificate mismatch"):
                client.api_client(file)("filter/search_rule")
            conn.return_value.request.assert_not_called()

    def test_changed_rule_protected(self):
        key = str(uuid.uuid4())
        name = next(iter(m.TARGETS))
        rule = dict(m.spec(name), uuid=key, action="pass")
        with self.assertRaisesRegex(RuntimeError, "Changed rule"):
            m.undo(lambda path: dict(rows=[rule], total=1), {name: key})
