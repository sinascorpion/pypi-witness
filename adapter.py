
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
