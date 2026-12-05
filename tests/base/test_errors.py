"""Tests for the package exception hierarchy and the SCPI error payload."""

import pytest

from scietex.hal.signal_generator.base.errors import (
    ScpiCommandError,
    ScpiError,
    ScpiParseError,
    SignalGeneratorError,
    TransportError,
    UnsupportedCapabilityError,
)


def test_every_error_derives_from_the_package_base() -> None:
    assert issubclass(TransportError, SignalGeneratorError)
    assert issubclass(ScpiParseError, SignalGeneratorError)
    assert issubclass(ScpiCommandError, SignalGeneratorError)
    assert issubclass(UnsupportedCapabilityError, SignalGeneratorError)


def test_unsupported_capability_is_also_not_implemented() -> None:
    error = UnsupportedCapabilityError("no such capability")
    assert isinstance(error, NotImplementedError)
    assert isinstance(error, SignalGeneratorError)


def test_scpi_command_error_exposes_code_message_and_command() -> None:
    error = ScpiCommandError(-113, "Undefined header", ":CHANnel1:BOGUS?")
    assert error.code == -113
    assert error.message == "Undefined header"
    assert error.command == ":CHANnel1:BOGUS?"
    text = str(error)
    assert "-113" in text
    assert "Undefined header" in text
    assert ":CHANnel1:BOGUS?" in text


def test_scpi_command_error_without_command_still_names_the_code() -> None:
    error = ScpiCommandError(-222, "Data out of range")
    assert error.command is None
    assert "-222" in str(error)
    assert "Data out of range" in str(error)


def test_scpi_parse_error_carries_the_raw_response() -> None:
    error = ScpiParseError("not-a-number", "a float")
    assert error.raw == "not-a-number"
    assert error.expected == "a float"
    assert "not-a-number" in str(error)


def test_scpi_error_struct_distinguishes_success_from_error() -> None:
    empty = ScpiError(code=0, message="No error")
    failure = ScpiError(code=-113, message="Undefined header")
    assert empty.is_error is False
    assert failure.is_error is True
    assert failure.code == -113


def test_scpi_error_is_immutable() -> None:
    error = ScpiError(code=0, message="No error")
    with pytest.raises(AttributeError):
        # Frozen msgspec structs reject attribute assignment at runtime.
        error.code = 1  # type: ignore[misc]
