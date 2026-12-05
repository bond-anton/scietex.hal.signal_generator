"""In-memory SCPI transports shared by the unit tests.

The scripted fake answers from a ``{command: response}`` map or a handler
callable and records every write as the exact bytes the transport received.
Responses are framed with ``\\r\\n`` so the client's terminator stripping is
exercised by every test that uses the fake.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping

Response = str | bytes
Handler = Callable[[str], Response]


def _normalize(command: str) -> str:
    return command.replace("\r", "").replace("\n", "").strip()


def _frame(response: Response) -> bytes:
    if isinstance(response, bytes):
        return response
    return response.encode("ascii") + b"\r\n"


class ScriptedScpiTransport:
    """A transport that answers a scripted map or handler.

    Args:
        responses: Mapping of command (with or without its terminator) to the
            response text. A ``str`` response gets ``\\r\\n`` appended; ``bytes``
            are returned untouched.
        handler: Callable receiving the decoded, terminator-stripped command
            and returning a response. Mutually exclusive with ``responses``;
            useful for sequences such as a draining error queue.

    Attributes:
        writes: Raw byte payloads received by :meth:`write`, in order.
        opened: Whether :meth:`open` ran.
        closed: Whether the last lifecycle call was :meth:`close`.
        open_calls: Number of times :meth:`open` was called.
        close_calls: Number of times :meth:`close` was called.
    """

    def __init__(
        self,
        responses: Mapping[str, Response] | None = None,
        handler: Handler | None = None,
    ) -> None:
        if responses is not None and handler is not None:
            raise ValueError("pass either responses or handler, not both")
        self._responses = {
            _normalize(command): response
            for command, response in (responses or {}).items()
        }
        self._handler = handler
        self.writes: list[bytes] = []
        self.opened = False
        self.closed = False
        self.open_calls = 0
        self.close_calls = 0

    @property
    def commands(self) -> list[str]:
        """The commands as decoded, terminator-stripped text."""
        return [write.decode("ascii").strip() for write in self.writes]

    async def open(self) -> None:
        self.opened = True
        self.closed = False
        self.open_calls += 1

    async def write(self, data: bytes) -> None:
        self.writes.append(data)

    async def read(self) -> bytes:
        if not self.writes:
            raise AssertionError("read() called before any write()")
        command = self.commands[-1]
        if self._handler is not None:
            return _frame(self._handler(command))
        try:
            response = self._responses[command]
        except KeyError:
            raise AssertionError(
                f"no scripted response for {command!r}; known commands: "
                f"{sorted(self._responses)!r}"
            ) from None
        return _frame(response)

    async def close(self) -> None:
        self.closed = True
        self.close_calls += 1
