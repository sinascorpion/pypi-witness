from urllib.request import urlopen
from test_witness import NAME, VERSION, FILE, SHA
from witness import release_url, receipt
import json

with urlopen(release_url(NAME, VERSION), timeout=15) as response:
    body = response.read(2000001).decode()
for digest, verdict in [(SHA, "MATCH"), ("0"*64, "MISMATCH")]:
    evidence = receipt(body, NAME, VERSION, FILE, digest)
    print(evidence)
    if json.loads(evidence)["verdict"] != verdict:
        raise RuntimeError("Unexpected live result")
