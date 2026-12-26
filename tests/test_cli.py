import os
import sys
import unittest

from es_ccc_check import cli
import es_ccc_check.__main__

SPECIMEN = b"21000418450200051332"
HELP = (b"usage: es-ccc-check FILE\n\n"
        b"Check one saved Spanish 20-digit account number.\n"
        b"FILE is one saved number. ASCII spaces are ignored.\n"
        b"A passing number is printed as 20 digits.\n")


class Capture:
    def __init__(self):
        self.value = ""

    def write(self, text):
        self.value += text

    def flush(self):
        pass


class Tests(unittest.TestCase):
    def invoke(self, args, data=None, forbid_open=False):
        old_args, old_out, old_err = sys.argv, sys.stdout, sys.stderr
        old_read, old_open = os.read, os.open
        out, err = Capture(), Capture()
        try:
            sys.argv, sys.stdout, sys.stderr = ["es-ccc-check"] + args, out, err
            if data is not None:
                os.read = lambda fd, size: data[:size]
            if forbid_open:
                def fail(*args):
                    raise AssertionError("unexpected open")
                os.open = fail
            status = cli.main()
        finally:
            sys.argv, sys.stdout, sys.stderr = old_args, old_out, old_err
            os.read, os.open = old_read, old_open
        return status, out.value.encode(), err.value.encode()

    def payload(self, data, expected, status=1):
        self.assertEqual(self.invoke(["tests/fixtures/empty.txt"], data),
                         (status, expected, b""))

    def success(self, data, digits=SPECIMEN):
        self.payload(data, b"es-ccc-check " + digits + b"\n", 0)

    def usage(self, args):
        self.assertEqual(self.invoke(args, forbid_open=True),
                         (2, b"", b"usage: es-ccc-check FILE\n"))

    def test_usage_zero_args(self): self.usage([])
    def test_usage_two_positionals(self): self.usage(["a", "b"])
    def test_usage_unknown_flag_does_not_open(self): self.usage(["--unknown", "missing"])
    def test_usage_dash_argument(self): self.usage(["-file"])
    def test_usage_newline_in_argument(self): self.usage(["-bad\nname"])
    def test_help_short(self): self.assertEqual(self.invoke(["-h"]), (0, HELP, b""))
    def test_help_long(self): self.assertEqual(self.invoke(["--help"]), (0, HELP, b""))
    def test_help_does_not_open(self): self.assertEqual(self.invoke(["--help"], forbid_open=True), (0, HELP, b""))

    def run_module(self, module, arg, columns=None):
        read_fd, write_fd = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.close(read_fd)
            os.dup2(write_fd, 1)
            os.dup2(write_fd, 2)
            os.close(write_fd)
            if columns is not None:
                os.putenv("COLUMNS", columns)
            os.execv(sys.executable, [sys.executable, "-B", "-m", module, arg])
        os.close(write_fd)
        output = b""
        while True:
            chunk = os.read(read_fd, 4096)
            if not chunk:
                break
            output += chunk
        os.close(read_fd)
        _, status = os.waitpid(pid, 0)
        return os.waitstatus_to_exitcode(status), output

    def test_help_columns_narrow(self):
        status, out = self.run_module("es_ccc_check", "--help", "20")
        self.assertEqual((status, b" ".join(out.split())), (0, b" ".join(HELP.split())))

    def test_help_columns_wide(self):
        status, out = self.run_module("es_ccc_check", "--help", "200")
        self.assertEqual((status, b" ".join(out.split())), (0, b" ".join(HELP.split())))

    def test_module_package(self): self.assertEqual(self.run_module("es_ccc_check", "samples/clean.txt"), (0, b"es-ccc-check " + SPECIMEN + b"\n"))
    def test_module_cli(self): self.assertEqual(self.run_module("es_ccc_check.cli", "samples/clean.txt"), (0, b"es-ccc-check " + SPECIMEN + b"\n"))
    def test_unreadable_missing(self): self.assertEqual(self.invoke(["missing-file"]), (1, b"error unreadable\n", b""))
    def test_unreadable_empty_path(self): self.assertEqual(self.invoke([""]), (1, b"error unreadable\n", b""))
    def test_unreadable_directory(self): self.assertEqual(self.invoke(["tests/fixtures"]), (1, b"error unreadable\n", b""))
    def test_unreadable_dash_filename(self): self.assertEqual(self.invoke(["-"]), (1, b"error unreadable\n", b""))
    def test_too_large_65(self): self.payload(b"x" * 65, b"error too-large\n")
    def test_too_large_64_digits_plus_lf(self): self.payload(b"1" * 64 + b"\n", b"error too-large\n")
    def test_bad_char_letter(self): self.payload(SPECIMEN + b"a", b"error bad-char\n")
    def test_bad_char_hyphen(self): self.payload(SPECIMEN + b"-", b"error bad-char\n")
    def test_bad_char_tab(self): self.payload(SPECIMEN + b"\t", b"error bad-char\n")
    def test_bad_char_cr(self): self.payload(SPECIMEN + b"\x0d", b"error bad-char\n")
    def test_bad_char_crlf(self): self.payload(SPECIMEN + b"\x0d\x0a", b"error bad-char\n")
    def test_bad_char_internal_lf(self): self.payload(SPECIMEN[:10] + b"\n" + SPECIMEN[10:], b"error bad-char\n")
    def test_bad_char_two_trailing_lfs(self): self.payload(SPECIMEN + b"\n\n", b"error bad-char\n")
    def test_bad_char_fullwidth(self): self.payload("１".encode() * 20 + b"\n", b"error bad-char\n")
    def test_bad_char_bom(self): self.payload(b"\xef\xbb\xbf" + SPECIMEN, b"error bad-char\n")
    def test_bad_length_empty(self): self.payload(b"", b"error bad-length\n")
    def test_bad_length_lone_lf(self): self.payload(b"\n", b"error bad-length\n")
    def test_bad_length_spaces_only(self): self.payload(b"   \n", b"error bad-length\n")
    def test_bad_length_19(self): self.payload(b"2100041845020005133", b"error bad-length\n")
    def test_bad_length_21(self): self.payload(b"210004184502000513320", b"error bad-length\n")
    def test_bad_length_19_with_spaces(self): self.payload(b"2100 0418 45 020005133", b"error bad-length\n")
    def test_bad_length_64_digits(self): self.payload(b"1" * 64, b"error bad-length\n")
    def test_ok_electronic(self):
        self.success(SPECIMEN)
        self.success(SPECIMEN + b"\n")
        weights = (1, 2, 4, 8, 5, 10, 9, 7, 3, 6)
        self.assertEqual(sum(int(chr(d)) * w for d, w in zip(b"0021000418", weights)), 95)
        self.assertEqual(sum(int(chr(d)) * w for d, w in zip(b"0200051332", weights)), 105)
    def test_ok_spaced(self): self.success(b"2100 0418 45 0200051332\n")
    def test_ok_extra_spaces(self): self.success(b"  2100  0418 45 0200051332  \n")
    def test_ok_64_byte_space_pad(self): self.success(b"2100 0418 45 0200051332".ljust(64, b" "))
    def test_ok_account_result_10(self): self.success(b"21000418410200051333", b"21000418410200051333")
    def test_ok_account_zeros(self): self.success(b"21000418400000000000", b"21000418400000000000")
    def test_ok_twenty_zeros(self): self.success(b"00000000000000000000", b"00000000000000000000")
    def test_ok_bank_remainder_1(self): self.success(b"00000002150200051332", b"00000002150200051332")
    def test_ok_bank_natural_1(self): self.success(b"00000009150200051332", b"00000009150200051332")
    def test_ok_account_weight_1(self): self.success(b"21000418441200051332", b"21000418441200051332")
    def test_ok_account_weight_2(self): self.success(b"21000418430300051332", b"21000418430300051332")
    def test_ok_account_natural_1(self): self.success(b"21000418410000000009", b"21000418410000000009")
    def test_ok_account_remainder_0(self): self.success(b"21000418400000000015", b"21000418400000000015")
    def test_ok_bank_remainder_0(self): self.success(b"00000015000000000000", b"00000015000000000000")
    def test_bad_check_second_digit(self): self.payload(b"21000418450200051333", b"error bad-check\n")
    def test_bad_check_first_digit(self): self.payload(b"21000418050200051332", b"error bad-check\n")
    def test_bad_check_second_only(self): self.payload(b"21000418440200051332", b"error bad-check\n")
    def test_bad_check_both(self): self.payload(b"21000418000200051332", b"error bad-check\n")
    def test_bad_check_result_10_stored_as_0(self): self.payload(b"21000418400200051333", b"error bad-check\n")
    def test_bad_check_result_11_stored_as_1(self): self.payload(b"21000418410000000000", b"error bad-check\n")
    def test_bad_check_reverse_weights(self): self.payload(b"21000418670200051332", b"error bad-check\n")
    def test_bad_check_unpadded(self): self.payload(b"21000418150200051332", b"error bad-check\n")
    def test_sample_clean(self): self.assertEqual(self.invoke(["samples/clean.txt"]), (0, b"es-ccc-check " + SPECIMEN + b"\n", b""))
    def test_sample_spaced(self): self.assertEqual(self.invoke(["samples/spaced.txt"]), (0, b"es-ccc-check " + SPECIMEN + b"\n", b""))
    def test_sample_fail(self): self.assertEqual(self.invoke(["samples/fail-check.txt"]), (1, b"error bad-check\n", b""))
    def test_help_bytes(self): self.assertEqual(self.invoke(["--help"]), (0, HELP, b""))
    def test_pyproject_bytes(self):
        with open('pyproject.toml', "rb") as source:
            self.assertEqual(source.read(), b'[build-system]\nrequires = ["setuptools>=77"]\nbuild-backend = "setuptools.build_meta"\n\n[project]\nname = "es-ccc-check"\nversion = "0.1.0"\ndescription = "Check one saved Spanish 20-digit account number offline."\nrequires-python = ">=3.9"\nlicense = "MIT"\nkeywords = ["spain", "ccc", "account-number", "check-digit", "modulus-11", "banking"]\n\n[project.scripts]\nes-ccc-check = "es_ccc_check.cli:main"\n\n[project.urls]\nHomepage = "https://github.com/bde-labs/es-ccc-check"\nIssues = "https://github.com/bde-labs/es-ccc-check/issues"\n\n[tool.setuptools]\npackages = ["es_ccc_check"]\n')
    def test_readme_bytes(self):
        with open('README.md', "rb") as source:
            self.assertEqual(source.read(), b'A saved Spanish account number is twenty digits, and two of them are check digits.\n\n[![Checks](https://github.com/bde-labs/es-ccc-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/es-ccc-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-green)\n\n## Quickstart\n\n```sh\nuvx --from git+https://github.com/bde-labs/es-ccc-check es-ccc-check samples/clean.txt\npipx install git+https://github.com/bde-labs/es-ccc-check\npython3 -B -m es_ccc_check samples/clean.txt\n```\n\nThe clean sample prints:\n\n```text\nes-ccc-check 21000418450200051332\n```\n\n`samples/spaced.txt` has the same number with spaces (`2100 0418 45 0200051332`) and prints the same line. `samples/fail-check.txt` changes the last digit and prints:\n\n```text\nerror bad-check\n```\n\n## What it checks\n\nThe number is the Spanish customer account number from ECBS TR 201 (February 2007), Spain chapter: four bank digits, four branch digits, two check digits, and ten account digits. ASCII spaces are removed. The first check digit covers the bank and branch after a `00` prefix. The second covers the account. Weights from the left are 1, 2, 4, 8, 5, 10, 9, 7, 3, 6. Each digit is multiplied by its weight, the products are added, and the total is divided by 11. The check digit is 11 minus the remainder. A subtraction result of 10 is stored as 1. A subtraction result of 11 is stored as 0.\n\nA passing file prints `es-ccc-check` and the twenty digits. Any other result prints `error` and one of `unreadable`, `too-large`, `bad-char`, `bad-length`, or `bad-check`. Usage errors print `usage: es-ccc-check FILE` and exit 2.\n\n## Scope and non-goals\n\nThe tool reads one saved file offline. It does not look up a bank, build an IBAN, or accept the short account-only form. A hyphen, a letter, or a second line is `bad-char`. The published example `21000418450200051332` is the passing specimen. The same weights read from the right would ask for different check digits, and this tool rejects that reading.\n\n## Contributing\n\nIssues, fixtures, and pull requests are welcome. Run `bash check` from the project directory. The check uses the Python standard library, stays offline, and does not need a network install.\n')
