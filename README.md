A saved Spanish account number is twenty digits, and two of them are check digits.

[![Checks](https://github.com/bde-labs/es-ccc-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/es-ccc-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-green)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/es-ccc-check es-ccc-check samples/clean.txt
pipx install git+https://github.com/bde-labs/es-ccc-check
python3 -B -m es_ccc_check samples/clean.txt
```

The clean sample prints:

```text
es-ccc-check 21000418450200051332
```

`samples/spaced.txt` has the same number with spaces (`2100 0418 45 0200051332`) and prints the same line. `samples/fail-check.txt` changes the last digit and prints:

```text
error bad-check
```

## What it checks

The number is the Spanish customer account number from ECBS TR 201 (February 2007), Spain chapter: four bank digits, four branch digits, two check digits, and ten account digits. ASCII spaces are removed. The first check digit covers the bank and branch after a `00` prefix. The second covers the account. Weights from the left are 1, 2, 4, 8, 5, 10, 9, 7, 3, 6. Each digit is multiplied by its weight, the products are added, and the total is divided by 11. The check digit is 11 minus the remainder. A subtraction result of 10 is stored as 1. A subtraction result of 11 is stored as 0.

A passing file prints `es-ccc-check` and the twenty digits. Any other result prints `error` and one of `unreadable`, `too-large`, `bad-char`, `bad-length`, or `bad-check`. Usage errors print `usage: es-ccc-check FILE` and exit 2.

## Scope and non-goals

The tool reads one saved file offline. It does not look up a bank, build an IBAN, or accept the short account-only form. A hyphen, a letter, or a second line is `bad-char`. The published example `21000418450200051332` is the passing specimen. The same weights read from the right would ask for different check digits, and this tool rejects that reading.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` from the project directory. The check uses the Python standard library, stays offline, and does not need a network install.
