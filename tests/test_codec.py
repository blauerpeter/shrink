import pytest

from app import codec


@pytest.mark.parametrize("n", [0, 1, 61, 62, 100000, 999999999])
def test_roundtrip(n):
    assert codec.decode(codec.encode(n)) == n


def test_zero_is_single_char():
    assert codec.encode(0) == "0"


def test_negative_rejected():
    with pytest.raises(ValueError):
        codec.encode(-1)


def test_invalid_char_rejected():
    with pytest.raises(ValueError):
        codec.decode("!!!")
