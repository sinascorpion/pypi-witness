# PyPI Witness

[Open the live PyPI verifier](https://pypi-witness.vercel.app) · Browser demo with JSON export. No wallet required.

A reusable PyPI metadata adapter for GenLayer Intelligent Contracts by [sinascorpion](https://github.com/sinascorpion).

A release bounty may require an agreed wheel to appear under a specific project and version. Given a precommitted SHA-256, validators can compare the claim with the exact file listed by PyPI. The contract stores a caller-scoped receipt for later review.

## Reproduce locally

Run from the repository root with Python 3.10+ and the standard library.

```sh
python build.py
python -m unittest -v
python demo.py
```

The first command bundles witness.py and adapter.py into a single contract.py. Tests run offline with a simulated runtime. The demo reads [requests 2.32.5](https://pypi.org/pypi/requests/2.32.5/json) once and checks a real wheel digest and an all-zero negative control. Expect MATCH followed by MISMATCH while that file remains listed and active.

## GenLayer integration

Load contract.py into a compatible GenLayer environment with no constructor arguments. Call verify with these positional arguments, using a fresh record ID for each observation.

```json
["demo-1","requests","2.32.5","requests-2.32.5-py3-none-any.whl","2462f94637a34fd532264295e186976db0f5d453d1cdd31473c85a6a161affb6"]
```

Call read(issuer, "demo-1") with the submitting address. An unknown key returns an empty string. Each address can write a given ID once. To embed the adapter in another contract, reuse release_url and check_claim before network access and call receipt inside a nondeterministic callback as shown in adapter.py.

| Verdict | Meaning |
| --- | --- |
| MATCH | Listed, active file with the claimed digest |
| MISMATCH | Active file with a different digest |
| YANKED | PyPI flags the file as withdrawn, regardless of digest |
| MISSING | The release has a nonempty inventory without that filename |

Only MATCH satisfies the example condition. A consuming contract must bind the expected claim and issuer independently. An arbitrary caller can supply a digest already published by PyPI.

## Trust and limits

Validators compare canonical JSON via strict_eq. File ordering, descriptions and download counts do not enter the receipt. Network failures, non-200 responses, duplicate matches and malformed target metadata abort the write. A registry change during consensus may require a retry with a fresh observation.

This checks registry metadata only. It neither downloads distributions nor proves authorship, code safety or continued availability. Versions must match the registry spelling exactly and use the supported public-version subset. Supported filenames end in .whl, .tar.gz or .zip. The parser rejects responses over two million characters after decoding.

Validation covers local logic, a simulated contract adapter and the live PyPI HTTP endpoint. GenVM execution and network consensus remain unverified.

## Interactive demo

Open [site/index.html](site/index.html) locally after cloning this repository. No build, wallet or API key is required. Press **Check against PyPI** to verify the example. **Try wrong hash** restores the sample and checks a deliberately incorrect digest. Save JSON downloads the current browser observation. Editing a field invalidates that observation.

The browser sends only the project name and version to PyPI. It compares the digest locally. A downloaded JSON file is not proof of consensus. For the contract path, use the verify and read calls above.

### Review checklist

| Scenario | Expected behaviour |
| --- | --- |
| Reverse file order or edit the release description | Identical canonical receipt |
| Repeat an ID from the same caller | Rejected without overwriting the first record |
| Reuse an ID from a second address | Separate record |
| Return an empty inventory or duplicate target filename | Abort without a verdict |
| Request an absent file on an otherwise populated release | MISSING |

The offline suite now includes 14 tests. For the optional live browser smoke test, install Python Playwright and Google Chrome, then run `python check_site.py`. It checks both digest outcomes and invalid input at 390px and 1280px. Pass a deployed URL as the first argument to check a hosted copy.

