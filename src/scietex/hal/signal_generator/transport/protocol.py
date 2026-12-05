"""The byte-pipe contract shared by every SCPI transport.

A transport moves frames, nothing else: it opens a connection, writes bytes,
returns exactly one response message per :meth:`ScpiTransport.read`, and closes.
Terminators, request/response pairing, error checking and decoding belong to
:class:`~.scpi.ScpiClient`, so swapping VXI-11 for a socket never changes SCPI
semantics.
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class ScpiTransport(Protocol):
    """A request/response byte pipe to an instrument.

    Implementations are asynchronous from the caller's point of view even when
    the backend (VXI-11, pyvisa) is blocking; the blocking call runs in a worker
    thread. One :meth:`read` consumes exactly one response message, including
    the terminator as framed by the wire, so a caller can strip it once.
    """

    async def open(self) -> None:
        """Establish the connection. Must be idempotent while already open."""
        ...

    async def write(self, data: bytes) -> None:
        """Send ``data`` verbatim, including any terminator the caller appended."""
        ...

    async def read(self) -> bytes:
        """Return the next complete response message as raw bytes."""
        ...

    async def close(self) -> None:
        """Release the connection. Must be safe to call more than once."""
        ...
