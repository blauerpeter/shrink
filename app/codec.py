"""Base62 encoding for turning sequential row ids into short slugs.

A monotonically increasing integer id keeps slugs collision-free without a
lookup, and base62 keeps them short and URL-safe (e.g. id 100000 -> "q0u").
"""

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
BASE = len(ALPHABET)
_INDEX = {char: i for i, char in enumerate(ALPHABET)}


def encode(number: int) -> str:
    """Encode a non-negative integer into a base62 slug."""
    if number < 0:
        raise ValueError("number must be non-negative")
    if number == 0:
        return ALPHABET[0]
    chars = []
    while number:
        number, remainder = divmod(number, BASE)
        chars.append(ALPHABET[remainder])
    return "".join(reversed(chars))


def decode(slug: str) -> int:
    """Decode a base62 slug back into its integer id."""
    number = 0
    for char in slug:
        try:
            number = number * BASE + _INDEX[char]
        except KeyError as exc:
            raise ValueError(f"invalid base62 character: {char!r}") from exc
    return number
