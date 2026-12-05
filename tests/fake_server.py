"""A tiny asyncio SCPI server for socket and loopback tests.

It speaks the same dialect as the bench unit: commands arrive newline
terminated, responses are ``\\r\\n`` terminated. Port 0 asks the kernel for a
free port; :meth:`FakeScpiServer.start` returns the bound one. Commands absent
from the response map produce ``-113,"Undefined header"``, which lets a test
exercise the client's error-queue path without scripting every header.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Mapping

_UNKNOWN_COMMAND = '-113,"Undefined header"'


def _normalize(text: str) -> str:
    return text.replace("\r", "").replace("\n", "").strip()


class FakeScpiServer:
    """An asyncio TCP server dispatching commands to a response map.

    Args:
        responses: Mapping of command (with or without its terminator) to the
            response text, without framing; the server appends ``\\r\\n``.

    Attributes:
        received: Commands as decoded, terminator-stripped text, in order.
    """

    def __init__(self, responses: Mapping[str, str]) -> None:
        self._responses = {
            _normalize(command): response for command, response in responses.items()
        }
        self._server: asyncio.AbstractServer | None = None
        self._port: int | None = None
        self.received: list[str] = []

    @property
    def port(self) -> int:
        """The bound port; raises until :meth:`start` ran."""
        if self._port is None:
            raise RuntimeError("server has not been started")
        return self._port

    async def start(self) -> int:
        """Start listening on ``127.0.0.1`` and return the bound port."""
        if self._server is not None:
            raise RuntimeError("server is already started")
        self._server = await asyncio.start_server(self._serve, "127.0.0.1", 0)
        sockets = self._server.sockets
        if not sockets:
            raise RuntimeError("server started without a listening socket")
        self._port = int(sockets[0].getsockname()[1])
        return self._port

    async def close(self) -> None:
        """Stop listening. Safe to call more than once."""
        server = self._server
        self._server = None
        if server is None:
            return
        server.close()
        await server.wait_closed()

    async def __aenter__(self) -> FakeScpiServer:
        await self.start()
        return self

    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
        await self.close()

    async def _serve(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        try:
            while True:
                line = await reader.readline()
                if not line:
                    break
                command = _normalize(line.decode("ascii", "replace"))
                self.received.append(command)
                response = self._responses.get(command, _UNKNOWN_COMMAND)
                writer.write(response.encode("ascii") + b"\r\n")
                await writer.drain()
        except ConnectionError:
            pass
        finally:
            writer.close()
            with contextlib.suppress(OSError):
                await writer.wait_closed()
