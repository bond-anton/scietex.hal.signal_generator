"""Parsing helpers for SCPI responses and formatting of SCPI values.

Everything here is a pure function: no transport, no I/O. A malformed response
raises :class:`ScpiParseError` carrying the original text, so a caller can name
the exact query that produced it.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from enum import Enum
from typing import TypeVar

from .errors import ScpiError, ScpiParseError

E = TypeVar("E", bound=Enum)

_SCPI_ERROR_RE = re.compile(r'^\s*(-?\d+)\s*,\s*"?([^"]*)"?\s*$')
_TRUE_TOKENS = frozenset({"ON", "1", "TRUE"})
_FALSE_TOKENS = frozenset({"OFF", "0", "FALSE"})


def normalize(raw: str) -> str:
    """Strip surrounding whitespace, including the transport's CR/LF."""
    return raw.strip()


def unquote(raw: str) -> str:
    """Strip one pair of surrounding double or single quotes, if present."""
    text = normalize(raw)
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    return text


def parse_float(raw: str) -> float:
    """Parse a SCPI numeric response such as ``+1.000000E+03`` or ``1e-06``."""
    try:
        return float(normalize(raw))
    except ValueError as exc:
        raise ScpiParseError(raw, "a float") from exc


def parse_int(raw: str) -> int:
    """Parse a SCPI integer response."""
    try:
        return int(normalize(raw), 10)
    except ValueError as exc:
        raise ScpiParseError(raw, "an integer") from exc


def parse_bool(raw: str) -> bool:
    """Parse any of ``ON/OFF``, ``1/0`` or ``TRUE/FALSE``, case-insensitively."""
    token = normalize(raw).upper()
    if token in _TRUE_TOKENS:
        return True
    if token in _FALSE_TOKENS:
        return False
    raise ScpiParseError(raw, "a boolean (ON/OFF, 1/0 or TRUE/FALSE)")


def parse_enum(
    raw: str,
    enum_type: type[E],
    aliases: Mapping[str, E] | None = None,
) -> E:
    """Parse a device enum spelling into ``enum_type``.

    Lookup order is the caller's alias map, then the member names, then the
    member values. The comparison is case-insensitive after whitespace
    normalization, so both long and short SCPI mnemonics can be carried by the
    alias map.
    """
    token = normalize(raw).upper()
    table = {
        normalize(alias).upper(): value for alias, value in (aliases or {}).items()
    }
    value = table.get(token)
    if value is not None:
        return value
    for member in enum_type:
        if token == member.name.upper():
            return member
    for member in enum_type:
        if token == str(member.value).upper():
            return member
    raise ScpiParseError(raw, f"a {enum_type.__name__} value")


def parse_scpi_error(raw: str) -> ScpiError:
    """Parse a ``:SYST:ERR?`` response such as ``0,"No error"``.

    The message quotes are optional because some firmware omits them.
    """
    match = _SCPI_ERROR_RE.match(raw)
    if match is None:
        raise ScpiParseError(raw, 'an error formatted as code,"message"')
    return ScpiError(code=int(match.group(1)), message=match.group(2))


def split_csv(raw: str) -> list[str]:
    """Split a comma-separated response, ignoring commas inside quotes.

    Quotes are kept so the caller can feed each field to :func:`unquote`, which
    is what ``INTernal,"AbsSine.bsv"`` needs.
    """
    fields: list[str] = []
    current: list[str] = []
    quoted = False
    for char in normalize(raw):
        if char == '"':
            quoted = not quoted
            current.append(char)
        elif char == "," and not quoted:
            fields.append("".join(current).strip())
            current = []
        else:
            current.append(char)
    fields.append("".join(current).strip())
    return fields


def format_scpi(value: str | bool | int | float) -> str:
    """Format a Python value as a SCPI command argument.

    Booleans become ``ON``/``OFF``, floats use 12 significant digits so common
    values stay readable, and integers and strings pass through. Device-specific
    enum tokens are supplied by the driver, not guessed here.
    """
    if isinstance(value, bool):
        return "ON" if value else "OFF"
    if isinstance(value, float):
        return f"{value:.12g}"
    return str(value)
