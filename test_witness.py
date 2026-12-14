import json
import unittest
from types import SimpleNamespace
from pathlib import Path
from witness import *

NAME = "requests"
VERSION = "2.32.5"
FILE = "requests-2.32.5-py3-none-any.whl"
SHA = "2462f94637a34fd532264295e186976db0f5d453d1cdd31473c85a6a161affb6"


class TestWitness(unittest.TestCase):
    def setUp(self):
        self.file = dict(filename=FILE, digests=dict(sha256=SHA), yanked=False)
        self.data = dict(info=dict(name=NAME, version=VERSION), urls=[self.file])

    def result(self, sha=SHA):
        return json.loads(receipt(json.dumps(self.data), NAME, VERSION, FILE, sha))["verdict"]

    def test_digest(self):
        self.assertEqual(self.result(), "MATCH")
        self.assertEqual(self.result("0"*64), "MISMATCH")

    def test_yanked(self):
        self.file["yanked"] = True
        self.assertEqual(self.result(), "YANKED")
        self.assertEqual(self.result("0"*64), "YANKED")

    def test_missing(self):
        self.file["filename"] = "other.whl"
        self.assertEqual(self.result(), "MISSING")

    def test_duplicate(self):
        self.data["urls"].append(self.file)
        self.assertRaises(ValueError, self.result)

    def test_wrong_version(self):
        self.data["info"]["version"] = "2.32.4"
        self.assertRaises(ValueError, self.result)

    def test_invalid_flag(self):
        self.file["yanked"] = "false"
        self.assertRaises(ValueError, self.result)

    def test_url(self):
        self.assertEqual(normalize("Example__Lib"), "example-lib")
        self.assertRaises(ValueError, release_url, "../foo", VERSION)
        self.assertRaises(ValueError, release_url, NAME, "1?x")

    def test_adapter(self):
        response = SimpleNamespace(status=200, body=json.dumps(self.data).encode())
        gl = SimpleNamespace(contract=SimpleNamespace(Contract=object), vm=SimpleNamespace(UserError=ValueError),
            message=SimpleNamespace(sender_address="alice"),
            public=SimpleNamespace(write=lambda f:f, view=lambda f:f),
            nondet=SimpleNamespace(web=SimpleNamespace(get=lambda url:response)),
            eq_principle=SimpleNamespace(strict_eq=lambda f:f()))
        scope = dict(gl=gl, TreeMap=dict, Address=str)
        exec(Path("contract.py").read_text().split("from genlayer.storage import TreeMap", 1)[1], scope)
        contract = scope["PyPIWitness"]()
        contract.records = {}
        args = ("demo", NAME, VERSION, FILE, SHA)
        response.status = 503
        self.assertRaises(ValueError, contract.verify, *args)
        self.assertFalse(contract.records)
        response.status = 200
        evidence = contract.verify(*args)
        self.assertEqual(json.loads(evidence)["verdict"], "MATCH")
        self.assertEqual(contract.read("alice", "demo"), evidence)
        self.assertRaises(ValueError, contract.verify, *args)
        gl.message.sender_address = "bob"
        self.assertEqual(contract.verify(*args), evidence)

    def test_irrelevant_fields_and_order(self):
        def observe():
            return receipt(json.dumps(self.data), NAME, VERSION, FILE, SHA)
        baseline = observe()
        self.data["info"]["description"] = "changed"
        self.data["urls"].insert(0, {"filename": "other.whl"})
        self.assertEqual(observe(), baseline)
        self.data["urls"].reverse()
        self.assertEqual(observe(), baseline)

    def test_wrong_project(self):
        self.data["info"]["name"] = "other"
        self.assertRaises(ValueError, self.result)

    def test_empty_inventory(self):
        self.data["urls"] = []
        self.assertRaises(ValueError, self.result)

    def test_bad_digest(self):
        self.file["digests"]["sha256"] = "abc"
        self.assertRaises(ValueError, self.result)

    def test_invalid_claim(self):
        self.assertRaises(ValueError, check_claim, "../release.whl", SHA)
        self.assertRaises(ValueError, check_claim, FILE, "ABC")

    def test_bundle_is_current(self):
        body = Path("contract.py").read_text().split("from genlayer.storage import TreeMap\n", 1)[1]
        self.assertEqual(body, Path("witness.py").read_text() + "\n" + Path("adapter.py").read_text())
