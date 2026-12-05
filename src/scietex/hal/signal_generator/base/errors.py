"""Exception hierarchy and SCPI error payload for the signal generator HAL.

These failures are transport-independent: they describe a driver that cannot
answer for a capability, a response that cannot belong to its query, or a device
that reported a SCPI error. ``TransportError`` is also defined here so callers
can catch a single package base class around the whole stack.
"""

import msgspec


class SignalGeneratorError(Exception):
    """Base class for every error raised by this package."""


class TransportError(SignalGeneratorError):
    """The byte pipe failed: connect, timeout, broken socket or VISA error."""


class ScpiParseError(SignalGeneratorError):
    """A response cannot belong to the query that produced it.

    Args:
        raw: The response text that failed to parse.
        expected: What the parser expected, named in the message.

    Attributes:
        raw (str): The original response text.
        expected (str): The expected shape, such as ``"a float"``.
    """

    def __init__(self, raw: str, expected: str = "a SCPI response") -> None:
        self.raw = raw
        self.expected = expected
        super().__init__(f"cannot parse {raw!r} as {expected}")


class ScpiCommandError(SignalGeneratorError):
    """The device reported a SCPI error for a command.

    Args:
        code: The numeric error code from ``:SYST:ERR?``.
        message: The device-supplied error message.
        command: The command that produced the error, when known.

    Attributes:
        code (int): The numeric error code.
        message (str): The device-supplied message.
        command (str | None): The offending command, or ``None``.
    """

    def __init__(self, code: int, message: str, command: str | None = None) -> None:
        self.code = code
        self.message = message
        self.command = command
        if command is None:
            detail = f"SCPI error {code}: {message}"
        else:
            detail = f"SCPI error {code} for {command!r}: {message}"
        super().__init__(detail)


class UnsupportedCapabilityError(SignalGeneratorError, NotImplementedError):
    """The driver does not implement this capability."""


class ScpiError(msgspec.Struct, frozen=True, kw_only=True):
    """A parsed ``:SYST:ERR?`` entry.

    Code zero means the error queue is empty, so this carries both success and
    failure; use :attr:`is_error` to tell them apart.
    """

    code: int
    message: str

    @property
    def is_error(self) -> bool:
        """Whether the code denotes a real device error."""
        return self.code != 0
