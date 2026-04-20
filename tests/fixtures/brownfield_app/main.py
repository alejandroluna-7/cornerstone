"""Brownfield fixture — intentionally flat, no tests, no CI, no ADRs."""


def add(a, b):
    return a + b


def subtract(a, b):
    return a - b


def main():
    print("Legacy app v0.1")
    print(add(1, 2))


if __name__ == "__main__":
    main()
