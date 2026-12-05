"""A stateful in-memory UTG4000A emulator for the driver tests.

The fake keeps the whole ``:CHANnel{n}:`` tree plus the system leaves in a
normalized string table seeded with the bench unit's defaults. A setter replaces
the stored text, a query returns it, and a scripted queue feeds ``:SYST:ERR?``
so the client's post-write error check can be exercised without a device.

Headers are compared upper-cased with the leading colon and any trailing query
mark removed, which is how SCPI matches mnemonics; values are stored verbatim so
a test can assert the exact token the driver emitted. Every byte the driver
sends is recorded in :attr:`FakeGeneratorTransport.writes`.
"""

from __future__ import annotations

import re

__all__ = ["FakeGeneratorTransport"]

_CHANNEL_RE = re.compile(r"^CHANNEL(\d+):(.+)$")

# The driver's own ``:SYSTem:ERR?`` and the client's ``:SYST:ERR?`` are the same
# leaf spelled at different mnemonic lengths.
_ERROR_HEADERS = frozenset({"SYST:ERR", "SYSTEM:ERR"})

_IDN = "UNI-T Technologies,UTG4162A,AWG4324360006,V2.00.0013"
_INFO = (
    "20220225,V2.00.0013,V2.00,AWG,UTG4000,160MHz,500.0MSa/s,2CH,"
    "UTG4162A,**,AWG4324360006,*,*"
)


def _num(value: float) -> str:
    return f"{value:.12g}"


# Leaves shared by both channels. Keys are upper-cased mnemonics below
# ``:CHANnel{n}:``.
_SHARED: dict[str, str] = {
    "OUTPUT": "0",
    "OUTPUT:SYNC": "ON",
    "LOAD": "1000",
    "INV": "0",
    "AMPLITUDE:UNIT": "VPP",
    "BASE:OFFSET": _num(0.0),
    "BASE:PHASE": _num(0.0),
    "BASE:DUTY": _num(50.0),
    "BASE:ARB": 'INTernal,"AbsSine.bsv"',
    "RAMP:SYMMETRY": _num(50.0),
    "MOD:TYPE": "AM",
    "MOD:FREQUENCY": _num(1e4),
    "MOD:WAVE": "SINe",
    "MOD:SOURCE": "INTernal",
    "MOD:DEPTH": _num(100.0),
    "MOD:ARB": 'INTernal,"AbsSine.bsv"',
    "FSK:FREQUENCY": _num(1e6),
    "PSK:PHASE": _num(90.0),
    "PWM:DUTY": _num(50.0),
    "SWEEP:TYPE": "LINe",
    "SWEEP:TIME": _num(1e-3),
    "BURST:TYPE": "NCYC",
    "BURST:PERIOD": _num(1e-3),
    "BURST:PHASE": _num(0.0),
    "BURST:CYCLES": "2",
    "HARMONIC:TYPE": "ODD",
    "HARMONIC:ORDER": "2",
    "ARB:MODE": "DDS",
    "TRIGGER:SOURCE": "INTernal",
}

# Per-channel values captured from the bench unit.
_CHANNEL_ONE: dict[str, str] = {
    "MODE": "MODulation",
    "BASE:FREQUENCY": _num(1e4),
    "BASE:PERIOD": _num(1e-4),
    "BASE:AMPLITUDE": _num(0.1),
    "BASE:WAVE": "SQUare",
    "BASE:HIGH": _num(0.05),
    "BASE:LOW": _num(-0.05),
    "SWEEP:FREQUENCY:START": _num(1e4),
    "SWEEP:FREQUENCY:STOP": _num(1e6),
}

_CHANNEL_TWO: dict[str, str] = {
    "MODE": "CONTinue",
    "BASE:FREQUENCY": _num(1e6),
    "BASE:PERIOD": _num(1e-6),
    "BASE:AMPLITUDE": _num(1.0),
    "BASE:WAVE": "SINe",
    "BASE:HIGH": _num(0.5),
    "BASE:LOW": _num(-0.5),
    "SWEEP:FREQUENCY:START": _num(1e6),
    "SWEEP:FREQUENCY:STOP": _num(1e6),
}


def _normalize(text: str) -> str:
    return text.replace("\r", "").replace("\n", "").strip()


def _header(text: str) -> str:
    return _normalize(text).lstrip(":").rstrip("?").upper()


class FakeGeneratorTransport:
    """A request/response transport backed by the bench defaults.

    Attributes:
        writes: Raw byte payloads received by :meth:`write`, in order.
        opened: Whether :meth:`open` ran.
        closed: Whether the last lifecycle call was :meth:`close`.
        open_calls: Number of :meth:`open` calls.
        close_calls: Number of :meth:`close` calls.
    """

    def __init__(self) -> None:
        self._values: dict[str, str] = {}
        self._errors: list[tuple[int, str]] = []
        self.writes: list[bytes] = []
        self.opened = False
        self.closed = False
        self.open_calls = 0
        self.close_calls = 0
        self._response = b""
        self._seed()

    # ------------------------------------------------------------------
    # Test hooks
    # ------------------------------------------------------------------
    def script_error(self, code: int, message: str) -> None:
        """Queue one ``:SYST:ERR?`` reply, consumed by the next query."""
        self._errors.append((code, message))

    def set_value(self, header: str, value: str) -> None:
        """Override a stored leaf, addressed without the channel name.

        ``header`` is matched like a query: case-insensitive, optional leading
        colon, so ``":CHANnel1:BASE:AMPLitude"`` and ``"channel1:base:amplitude"``
        both work.
        """
        self._values[_header(header)] = value

    @property
    def commands(self) -> list[str]:
        """Every command as decoded, terminator-stripped text."""
        return [write.decode("ascii").strip() for write in self.writes]

    @property
    def data_commands(self) -> list[str]:
        """Every command except the client's ``:SYST:ERR?`` polls."""
        return [
            command
            for command in self.commands
            if _header(command) not in _ERROR_HEADERS
        ]

    # ------------------------------------------------------------------
    # ScpiTransport
    # ------------------------------------------------------------------
    async def open(self) -> None:
        self.opened = True
        self.closed = False
        self.open_calls += 1

    async def write(self, data: bytes) -> None:
        self.writes.append(data)
        self._response = self._respond(_normalize(data.decode("ascii")))

    async def read(self) -> bytes:
        return self._response

    async def close(self) -> None:
        self.closed = True
        self.close_calls += 1

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    def _seed(self) -> None:
        for channel, overrides in ((1, _CHANNEL_ONE), (2, _CHANNEL_TWO)):
            leaves = {**_SHARED, **overrides}
            for leaf, value in leaves.items():
                self._values[f"CHANNEL{channel}:{leaf}"] = value
        self._values.update(
            {
                "*IDN": _IDN,
                "SYSTEM:INFO": _INFO,
                "SYSTEM:LANG": "ENGLish",
                "SYSTEM:BEEP": "1",
                "SYSTEM:LOCK": "0",
            }
        )

    def _respond(self, text: str) -> bytes:
        if text.endswith("?"):
            answer = self._answer(text[:-1])
        else:
            header, _, value = text.partition(" ")
            self._apply(_header(header), value)
            answer = ""
        return answer.encode("ascii") + b"\r\n"

    def _answer(self, query: str) -> str:
        header = _header(query)
        if header in _ERROR_HEADERS:
            return self._pop_error()
        if header in self._values:
            return self._values[header]
        self.script_error(-113, "Undefined header")
        return ""

    def _apply(self, header: str, value: str) -> None:
        if header not in self._values:
            self.script_error(-113, "Undefined header")
            return
        self._values[header] = value
        match = _CHANNEL_RE.match(header)
        if match is not None and match.group(2) == "BASE:FREQUENCY":
            try:
                period = 1.0 / float(value)
            except (ValueError, ZeroDivisionError):
                return
            self._values[f"CHANNEL{match.group(1)}:BASE:PERIOD"] = _num(period)

    def _pop_error(self) -> str:
        if self._errors:
            code, message = self._errors.pop(0)
            return f'{code},"{message}"'
        return '0,"No error"'
