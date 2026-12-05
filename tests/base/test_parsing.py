"""Tests for the pure SCPI parsing and formatting helpers."""

import math
from enum import Enum

import pytest

from scietex.hal.signal_generator.base.errors import ScpiParseError
from scietex.hal.signal_generator.base.parsing import (
    format_scpi,
    normalize,
    parse_bool,
    parse_enum,
    parse_float,
    parse_int,
    parse_scpi_error,
    split_csv,
    unquote,
)


class Waveform(str, Enum):
    SINE = "sine"
    SQUARE = "square"
    RAMP_UP = "ramp_up"


ALIASES = {
    "SINe": Waveform.SINE,
    "SQUare": Waveform.SQUARE,
    "RAMPUP": Waveform.RAMP_UP,
}


def test_normalize_strips_whitespace_and_terminators() -> None:
    assert normalize("  1.5\r\n") == "1.5"
    assert normalize("\tON \n") == "ON"


def test_unquote_strips_one_quote_pair() -> None:
    assert unquote('"AbsSine.bsv"') == "AbsSine.bsv"
    assert unquote("'AbsSine.bsv'") == "AbsSine.bsv"
    assert unquote("plain") == "plain"
    assert unquote('"mismatched') == '"mismatched'


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("+1.000000E+03", 1000.0),
        ("1e-6", 1e-6),
        ("-0.0", -0.0),
        (" 2.5\r\n", 2.5),
    ],
)
def test_parse_float_accepts_device_spellings(raw: str, expected: float) -> None:
    assert parse_float(raw) == expected


def test_parse_float_preserves_the_negative_zero_sign() -> None:
    assert math.copysign(1.0, parse_float("-0.000000E+00")) == -1.0


def test_parse_float_rejects_garbage() -> None:
    with pytest.raises(ScpiParseError) as caught:
        parse_float("not-a-number")
    assert caught.value.raw == "not-a-number"


def test_parse_int_accepts_sign_and_whitespace() -> None:
    assert parse_int("+1") == 1
    assert parse_int(" -42\r\n") == -42


def test_parse_int_rejects_a_float() -> None:
    with pytest.raises(ScpiParseError):
        parse_int("1.5")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("ON", True),
        ("on", True),
        ("1", True),
        ("TRUE", True),
        ("OFF", False),
        ("off", False),
        ("0", False),
        ("FALSE", False),
    ],
)
def test_parse_bool_accepts_both_device_dialects(raw: str, expected: bool) -> None:
    assert parse_bool(raw) is expected


def test_parse_bool_rejects_unknown_tokens() -> None:
    with pytest.raises(ScpiParseError):
        parse_bool("yes")


def test_parse_enum_prefers_alias_map_then_names_then_values() -> None:
    assert parse_enum("SIN", Waveform, {**ALIASES, "SIN": Waveform.SINE}) is (
        Waveform.SINE
    )
    assert parse_enum("RAMP_UP", Waveform, ALIASES) is Waveform.RAMP_UP
    assert parse_enum("square", Waveform, ALIASES) is Waveform.SQUARE


def test_parse_enum_rejects_an_unknown_value() -> None:
    with pytest.raises(ScpiParseError) as caught:
        parse_enum("triangle", Waveform, ALIASES)
    assert caught.value.raw == "triangle"


@pytest.mark.parametrize(
    ("raw", "code", "message"),
    [
        ('0,"No error"', 0, "No error"),
        ('-113,"Undefined header"', -113, "Undefined header"),
        ("0,No error", 0, "No error"),
        ('  -222 , "Data out of range" \r\n', -222, "Data out of range"),
    ],
)
def test_parse_scpi_error_accepts_quoted_and_bare_messages(
    raw: str, code: int, message: str
) -> None:
    error = parse_scpi_error(raw)
    assert error.code == code
    assert error.message == message


def test_parse_scpi_error_rejects_another_shape() -> None:
    with pytest.raises(ScpiParseError) as caught:
        parse_scpi_error("Undefined header")
    assert caught.value.raw == "Undefined header"


def test_split_csv_is_quote_aware() -> None:
    assert split_csv('INTernal,"AbsSine.bsv"') == ["INTernal", '"AbsSine.bsv"']
    assert split_csv('A,"B,C",D') == ["A", '"B,C"', "D"]


def test_split_csv_and_unquote_extract_an_arb_name() -> None:
    fields = split_csv('INTernal,"AbsSine.bsv"')
    assert unquote(fields[1]) == "AbsSine.bsv"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (True, "ON"),
        (False, "OFF"),
        (1.0, "1"),
        (0.5, "0.5"),
        (1e-6, "1e-06"),
        (42, "42"),
        ("SINe", "SINe"),
    ],
)
def test_format_scpi(value: str | bool | int | float, expected: str) -> None:
    assert format_scpi(value) == expected
