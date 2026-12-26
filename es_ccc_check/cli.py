import os
import sys

HELP = ("usage: es-ccc-check FILE\n\n"
        "Check one saved Spanish 20-digit account number.\n"
        "FILE is one saved number. ASCII spaces are ignored.\n"
        "A passing number is printed as 20 digits.\n")
WEIGHTS = (1, 2, 4, 8, 5, 10, 9, 7, 3, 6)


def check_digit(field: bytes) -> int:
    total = sum(int(chr(digit)) * weight for digit, weight in zip(field, WEIGHTS))
    result = 11 - total % 11
    return 1 if result == 10 else 0 if result == 11 else result


def main() -> int:
    args = sys.argv[1:]
    if len(args) == 1 and args[0] in ("-h", "--help"):
        print(HELP, end="")
        return 0
    if len(args) != 1 or (args[0].startswith("-") and args[0] != "-"):
        print("usage: es-ccc-check FILE", file=sys.stderr)
        return 2
    try:
        fd = os.open(args[0], os.O_RDONLY)
        try:
            raw = os.read(fd, 65)
        finally:
            os.close(fd)
    except OSError:
        print("error unreadable")
        return 1
    if len(raw) == 65:
        print("error too-large")
        return 1
    if raw.endswith(b"\n"):
        raw = raw[:-1]
    if any(byte != 32 and not 48 <= byte <= 57 for byte in raw):
        print("error bad-char")
        return 1
    digits = raw.replace(b" ", b"")
    if len(digits) != 20:
        print("error bad-length")
        return 1
    if (check_digit(b"00" + digits[:8]) != int(chr(digits[8])) or
            check_digit(digits[10:]) != int(chr(digits[9]))):
        print("error bad-check")
        return 1
    print("es-ccc-check " + digits.decode("ascii"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
