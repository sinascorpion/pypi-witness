# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }
import genlayer as gl
from genlayer.types import Address
from genlayer.storage import TreeMap
import json
import re


def normalize(name):
    if not re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9._-]{0,98}[a-zA-Z0-9])?", name):
        raise ValueError("Invalid project")
    return re.sub(r"[-_.]+", "-", name).lower()


def release_url(name, version):
    if not re.fullmatch(r"[0-9][A-Za-z0-9._-]{0,79}", version):
        raise ValueError("Use an exact public version")
    return "https://pypi.org/pypi/" + normalize(name) + "/" + version + "/json"


def check_claim(filename, expected):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._+-]{0,239}\.(whl|tar\.gz|zip)", filename):
        raise ValueError("Invalid distribution filename")
    if not re.fullmatch("[0-9a-f]{64}", expected):
        raise ValueError("Expected lowercase SHA256")


def receipt(body, name, version, filename, expected):
    url = release_url(name, version)
    check_claim(filename, expected)
    if len(body) > 2000000:
        raise ValueError("Oversized metadata")
    data = json.loads(body)
    info = data["info"]
    if normalize(info["name"]) != normalize(name) or info["version"] != version:
        raise ValueError("Release identity mismatch")
    files = data["urls"]
    if not isinstance(files, list) or not files:
        raise ValueError("No file inventory")
    matches = [f for f in files if f["filename"] == filename]
    if len(matches) > 1:
        raise ValueError("Ambiguous artifact")
    result = dict(source=url, filename=filename, expected=expected, verdict="MISSING")
    if matches:
        f = matches[0]
        digest = f["digests"]["sha256"]
        if not re.fullmatch("[0-9a-f]{64}", digest) or type(f["yanked"]) is not bool:
            raise ValueError("Malformed file metadata")
        verdict = "MATCH" if digest == expected else "MISMATCH"
        result.update(observed=digest, yanked=f["yanked"],
                      verdict="YANKED" if f["yanked"] else verdict)
    return json.dumps(result, sort_keys=True, separators=(",", ":"))


class PyPIWitness(gl.contract.Contract):
    records: TreeMap[str, str]

    def __init__(self):
        pass

    @gl.public.write
    def verify(self, record_id: str, name: str, version: str, filename: str, expected: str) -> str:
        if not re.fullmatch("[A-Za-z0-9_-]{1,64}", record_id):
            raise gl.vm.UserError("Invalid record ID")
        key = str(gl.message.sender_address) + "/" + record_id
        if key in self.records:
            raise gl.vm.UserError("Record already exists")
        try:
            url = release_url(name, version)
            check_claim(filename, expected)
        except ValueError as exc:
            raise gl.vm.UserError(str(exc))

        def observe():
            response = gl.nondet.web.get(url)
            if response.status != 200 or response.body is None:
                raise gl.vm.UserError("Release unavailable")
            try:
                return receipt(response.body.decode("utf-8"), name, version, filename, expected)
            except (TypeError, KeyError, ValueError):
                raise gl.vm.UserError("Invalid PyPI evidence")

        evidence = gl.eq_principle.strict_eq(observe)
        self.records[key] = evidence
        return evidence

    @gl.public.view
    def read(self, issuer: Address, record_id: str) -> str:
        return self.records.get(str(issuer) + "/" + record_id, "")
