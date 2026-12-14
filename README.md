# PyPI Witness

[Open the live PyPI verifier](https://pypi-witness.vercel.app) · Browser demo with JSON export. No wallet required.

A reusable PyPI metadata adapter for GenLayer Intelligent Contracts by [sinascorpion](https://github.com/sinascorpion).

A release bounty may require an agreed wheel to appear under a specific project and version. Given a precommitted SHA-256, validators can compare the claim with the exact file listed by PyPI. The contract stores a caller-scoped receipt for later review.

## Verify the Clarke deployment

The contract runs on GenLayer Clarke with the GenVM 0.4 Python runtime. Its four test records were read back through the public read method. The Explorer links identify the underlying chain transactions. Each GenLayer ID identifies the corresponding consensus decision.

- Contract `0xDC1AFd568B3978e797d583fB106213BCBE6282B3`
- Issuer `0x67B8Db39d0cB04Ec9e87aC265aCe06DF07B704A7`
- [Read-back records](site/clarke.json) · [Read-only verifier](verify-clarke.mjs)

| Record ID | Chain Explorer | GenLayer transaction ID |
| --- | --- | --- |
| deploy | [Deploy](https://scan.testnet-chain.genlayer.com/tx/0x2e967164d7c81f29a0c42f22025b707c488cca64b470ce70c713049f547388c8) | `0xcfbfc02fa0d7d2f5a12675d4895529a5e329af43314f876f07a2a1edb8ce9ed2` |
| match-1 | [MATCH](https://scan.testnet-chain.genlayer.com/tx/0x526782b05f7605638f2b9b1aa0ff2e605880296ab237000b78dba94f93fcb177) | `0x9e5b31e8645c1a60b669e7c9478aa2f592649a55f05c662ceedb9fa9f38da5b7` |
| mismatch-1 | [MISMATCH](https://scan.testnet-chain.genlayer.com/tx/0xf9460e085e1133233a35ba61e76cc43c50162c85e09ac232e36dcf2bf18e9a51) | `0x6232adedb51dd6cb3eb16d702da175dcaa4226b2b340e1416855c1c78462581e` |
| missing-1 | [MISSING](https://scan.testnet-chain.genlayer.com/tx/0x16ea83f2315c75b9ad9764c023baf186d2724b514ae1b8a4ca1af1bedb216e08) | `0xd715bd60671845bd533c92f97d095338a402ee67d5ffe30be2d9fa4326f6feac` |
| yanked-1 | [YANKED](https://scan.testnet-chain.genlayer.com/tx/0xd76f1d2d3b7ac743e4c6fa13b9eb54b39e3eb89d141cfda06aa2f0fa7f4a07bb) | `0x6c8cf1c869ce948a80992dc5327505da6a84602910a7c69de26600b24e6138f9` |

The first two calls use the same requests 2.32.5 wheel with the published hash and an intentionally incorrect digest of 64 f characters. The third names an absent file. The fourth uses the withdrawn requests 2.32.0 wheel with its correct digest to demonstrate that withdrawal takes precedence.

### Independent checks

From the repository root with Node.js 22 or later, run the following commands. No wallet or private key is needed.

```sh
npm ci --ignore-scripts
npm run verify
```

The verifier checks the Clarke AddressManager, transaction logs, sender, consensus outcome and deployed source bytes. It compares all four stored records with the JSON snapshot and checks the corresponding consensus outputs. It prints the current status for each transaction. ACCEPTED may still be challenged before FINALIZED.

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

The release API can be unavailable to a validator. Retry a failed lookup only after checking whether a receipt was already stored.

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

The offline suite now includes 14 tests. For the optional live browser smoke test, install Python Playwright and Google Chrome, then run `python check_site.py`. It checks live digest comparisons, a missing file, JSON downloads, invalid input and simulated withdrawal and outage responses at 390px and 1280px. Pass a deployed URL as the first argument to check a hosted copy.

