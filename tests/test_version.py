"""The package version follows the documented three-part numeric scheme."""

from scietex.hal.signal_generator import __version__


def test_version_is_three_numeric_parts() -> None:
    parts = __version__.split(".")
    assert len(parts) == 3
    assert all(part.isdigit() for part in parts)
    assert len(__version__) == len(__version__.strip())


def test_version_is_not_zero() -> None:
    assert sum(int(part) for part in __version__.split(".")) > 0
