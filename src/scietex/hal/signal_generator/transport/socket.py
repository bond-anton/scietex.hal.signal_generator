"""Raw TCP SCPI transport for a future firmware that exposes port 5025.

The bench UTG4162A closes port 5025, so this is not the default; it exists
because the SCPI dialect is identical and a network socket is the cheapest
transport to emulate. Framing is newline-delimited, matching the VXI-11 path:
one ``readuntil(b"\\n")`` returns exactly one response message.
"""

from __future__ import annotations

import asyncio
import contextlib

from ..base.errors import TransportError

_TERMINATOR = b"\n"


class SocketTransport:
    """A newline-framed SCPI byte pipe over TCP.

    Args:
        host: Instrument address.
        port: TCP port; 5025 is the SCPI raw-socket convention.
        command_timeout_s: Timeout in seconds for connect, write and read.

    Every failure — refused connection, timeout, early close — is raised as
    :class:`TransportError`, never a bare socket exception.
    """

    def __init__(
        self,
        host: str,
        port: int = 5025,
        command_timeout_s: float = 2.0,
    ) -> None:
        self._host = host
        self._port = port
        self._command_timeout_s = command_timeout_s
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None

    async def open(self) -> None:
        """Connect to the instrument. A no-op while already open."""
        if self._writer is not None:
            return
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(self._host, self._port),
                self._command_timeout_s,
            )
        except asyncio.TimeoutError as exc:
            raise TransportError(
                f"timed out connecting to {self._host}:{self._port} "
                f"after {self._command_timeout_s:g} s"
            ) from exc
        except OSError as exc:
            raise TransportError(
                f"cannot connect to {self._host}:{self._port}: {exc}"
            ) from exc
        self._reader = reader
        self._writer = writer

    async def write(self, data: bytes) -> None:
        """Send ``data`` and flush it to the socket."""
        _, writer = self._require_open()
        try:
            writer.write(data)
            await asyncio.wait_for(writer.drain(), self._command_timeout_s)
        except asyncio.TimeoutError as exc:
            raise TransportError(
                f"timed out writing to {self._host}:{self._port}"
            ) from exc
        except OSError as exc:
            raise TransportError(
                f"write to {self._host}:{self._port} failed: {exc}"
            ) from exc

    async def read(self) -> bytes:
        """Return one response message, terminator included."""
        reader, _ = self._require_open()
        try:
            return await asyncio.wait_for(
                reader.readuntil(_TERMINATOR),
                self._command_timeout_s,
            )
        except asyncio.TimeoutError as exc:
            raise TransportError(
                f"timed out reading from {self._host}:{self._port}"
            ) from exc
        except asyncio.IncompleteReadError as exc:
            raise TransportError(
                f"connection to {self._host}:{self._port} closed before a "
                f"complete response ({len(exc.partial)} bytes received)"
            ) from exc
        except asyncio.LimitOverrunError as exc:
            raise TransportError(
                f"no newline within the read buffer from {self._host}:{self._port}"
            ) from exc
        except OSError as exc:
            raise TransportError(
                f"read from {self._host}:{self._port} failed: {exc}"
            ) from exc

    async def close(self) -> None:
        """Close the socket. Safe to call more than once."""
        writer = self._writer
        self._reader = None
        self._writer = None
        if writer is None:
            return
        writer.close()
        # The peer may already have reset the connection; there is nothing left
        # to flush and close must not turn teardown into a failure.
        with contextlib.suppress(OSError):
            await writer.wait_closed()

    def _require_open(self) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        if self._reader is None or self._writer is None:
            raise TransportError(
                f"socket transport to {self._host}:{self._port} is not open"
            )
        return self._reader, self._writer
