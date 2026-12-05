"""SCPI framing on top of a byte-pipe transport.

The transport knows nothing about `\\n`, response termination or the device
error queue; this client owns all three. Every write/read pair is serialized by
one :class:`asyncio.Lock` because VXI-11 and socket transports are strictly
request/response: two interleaved tasks would read each other's replies.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable
from typing import TypeVar

from ..base.errors import ScpiCommandError, ScpiError, TransportError
from ..base.parsing import (
    parse_bool,
    parse_float,
    parse_int,
    parse_scpi_error,
)
from .protocol import ScpiTransport

T = TypeVar("T")

ERROR_QUERY = ":SYST:ERR?"
"""The device error-queue query; also the command named in a check failure."""

_ERROR_DRAIN_LIMIT = 64
"""Guard against a device whose queue never returns code zero."""


class ScpiClient:
    """Serialize SCPI traffic over a :class:`ScpiTransport`.

    Args:
        transport: The byte pipe to drive.
        terminator: Command terminator appended to every write. The unit under
            test expects ``"\\n"``; VXI-11's own terminator remains unset.
        timeout: Per-operation timeout in seconds. The transport's blocking
            backend is also bounded by this at the client level.
        check_errors: When true, :meth:`write` polls ``:SYST:ERR?`` afterwards
            and raises :class:`ScpiCommandError` on a non-zero code. Off by
            default because a streaming caller pays one round trip per write;
            a driver that wants the safety turns it on explicitly.

    The client owns one :class:`asyncio.Lock`, so concurrent :meth:`query` and
    :meth:`write` calls cannot interleave their request/response pairs.
    """

    def __init__(
        self,
        transport: ScpiTransport,
        *,
        terminator: str = "\n",
        timeout: float = 2.0,
        check_errors: bool = False,
    ) -> None:
        self._transport = transport
        self._terminator = terminator
        self._timeout = timeout
        self._check_errors = check_errors
        self._lock = asyncio.Lock()

    async def open(self) -> None:
        """Open the underlying transport."""
        await self._translated(self._transport.open(), "opening the transport")

    async def close(self) -> None:
        """Close the underlying transport. Idempotent."""
        await self._translated(self._transport.close(), "closing the transport")

    async def write(self, command: str) -> None:
        """Send one command terminated by ``"\\n"``.

        With ``check_errors`` enabled the device error queue is read afterwards,
        under the same lock, and a non-zero entry is raised as
        :class:`ScpiCommandError` naming ``command``.
        """
        async with self._lock:
            await self._send(command)
            if self._check_errors:
                await self._raise_for_pending_error(command)

    async def query(self, command: str) -> str:
        """Send ``command`` and return its response without the terminator."""
        async with self._lock:
            return await self._query(command)

    async def query_float(self, command: str) -> float:
        """Query a numeric response such as ``+1.000000E+03``."""
        return parse_float(await self.query(command))

    async def query_int(self, command: str) -> int:
        """Query an integer response."""
        return parse_int(await self.query(command))

    async def query_bool(self, command: str) -> bool:
        """Query a boolean response such as ``ON`` or ``0``."""
        return parse_bool(await self.query(command))

    async def check_error(self, command: str | None = None) -> ScpiError:
        """Read ``:SYST:ERR?`` and raise on a non-zero code.

        Args:
            command: The command that produced the error, carried into the
                exception so ``-113 Undefined header`` names the offending
                header instead of only the error code.

        Returns:
            The empty-queue entry (``code == 0``) when no error is pending.
        """
        async with self._lock:
            return await self._raise_for_pending_error(command)

    async def drain_errors(self) -> tuple[ScpiError, ...]:
        """Read the error queue until it reports code zero.

        Returns only the real errors, newest first as the device reports them.
        At most 64 entries are read so a stuck queue cannot spin forever. The
        whole drain holds the lock so another task cannot inject a reply
        between two queue reads.
        """
        errors: list[ScpiError] = []
        async with self._lock:
            for _ in range(_ERROR_DRAIN_LIMIT):
                error = parse_scpi_error(await self._query(ERROR_QUERY))
                if not error.is_error:
                    break
                errors.append(error)
        return tuple(errors)

    async def __aenter__(self) -> ScpiClient:
        await self.open()
        return self

    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
        await self.close()

    async def _query(self, command: str) -> str:
        await self._send(command)
        return await self._read()

    async def _raise_for_pending_error(self, command: str | None) -> ScpiError:
        error = parse_scpi_error(await self._query(ERROR_QUERY))
        if error.is_error:
            raise ScpiCommandError(error.code, error.message, command)
        return error

    async def _send(self, command: str) -> None:
        data = (command + self._terminator).encode("ascii")
        await self._translated(self._transport.write(data), f"writing {command!r}")

    async def _read(self) -> str:
        raw = await self._translated(self._transport.read(), "reading a response")
        return raw.decode("ascii", "replace").strip("\r\n")

    async def _translated(self, awaitable: Awaitable[T], description: str) -> T:
        try:
            return await asyncio.wait_for(awaitable, self._timeout)
        except asyncio.TimeoutError as exc:
            raise TransportError(
                f"timed out after {self._timeout:g} s while {description}"
            ) from exc
        except OSError as exc:
            raise TransportError(
                f"transport failed while {description}: {exc}"
            ) from exc
