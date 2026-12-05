"""The default transport: VXI-11 over ``python-vxi11``.

``python-vxi11`` is synchronous, so every device call is a thread hop. One
VXI-11 RPC is in flight per call; serialization across a request/response pair
is the :class:`~.scpi.ScpiClient` lock's job. A cancelled task can leave its
call running in the worker thread until the instrument timeout fires, which is
why the timeout is short by default.

``term_char`` is passed as ``None`` at construction: the 0.9 setter is broken,
and leaving it unset means ``write_raw`` appends nothing. The client appends
``"\\n"`` itself.
"""

from __future__ import annotations

import asyncio
import contextlib
import importlib
from types import ModuleType
from typing import Protocol

from ..base.errors import TransportError

_INSTALL_HINT = "pip install 'scietex.hal.signal_generator[vxi11]'"


def _require_vxi11() -> ModuleType:
    """Import ``python-vxi11`` or fail with the exact install command."""
    try:
        return importlib.import_module("vxi11")
    except ImportError as exc:
        raise ImportError(
            f"the VXI-11 transport requires python-vxi11; install it with "
            f"{_INSTALL_HINT} (Python 3.13 and later also need standard-xdrlib, "
            f"which that extra includes)"
        ) from exc


class _Vxi11Instrument(Protocol):
    """The ``vxi11.Instrument`` surface this transport drives."""

    timeout: float

    def write_raw(self, data: bytes) -> int: ...

    def read_raw(self) -> bytes: ...

    def close(self) -> None: ...


class Vxi11Transport:
    """A VXI-11 byte pipe, one blocking RPC per thread hop.

    Args:
        host: Instrument address or hostname.
        command_timeout_s: Instrument timeout in seconds, applied to the VXI-11
            call itself so a stuck RPC cannot pin a worker thread indefinitely.
    """

    def __init__(self, host: str, command_timeout_s: float = 2.0) -> None:
        self._host = host
        self._command_timeout_s = command_timeout_s
        self._instrument: _Vxi11Instrument | None = None
        self._backend_error: type[Exception] = OSError

    async def open(self) -> None:
        """Create the instrument link. A no-op while already open."""
        if self._instrument is not None:
            return
        module = _require_vxi11()
        self._backend_error = getattr(module, "Vxi11Exception", OSError)
        try:
            instrument = await asyncio.to_thread(
                module.Instrument,
                self._host,
                term_char=None,
            )
        except (OSError, self._backend_error) as exc:
            raise TransportError(
                f"cannot open VXI-11 link to {self._host}: {exc}"
            ) from exc
        instrument.timeout = self._command_timeout_s
        self._instrument = instrument

    async def write(self, data: bytes) -> None:
        """Send ``data`` verbatim through ``write_raw``."""
        instrument = self._require_open()
        try:
            await asyncio.to_thread(instrument.write_raw, data)
        except (OSError, self._backend_error) as exc:
            raise TransportError(f"VXI-11 write to {self._host} failed: {exc}") from exc

    async def read(self) -> bytes:
        """Return one response message from ``read_raw``."""
        instrument = self._require_open()
        try:
            return await asyncio.to_thread(instrument.read_raw)
        except (OSError, self._backend_error) as exc:
            raise TransportError(
                f"VXI-11 read from {self._host} failed: {exc}"
            ) from exc

    async def close(self) -> None:
        """Close the link. Safe to call more than once."""
        instrument = self._instrument
        self._instrument = None
        if instrument is None:
            return
        # The link is already gone; a failed close leaves nothing to retry.
        with contextlib.suppress(OSError, self._backend_error):
            await asyncio.to_thread(instrument.close)

    def _require_open(self) -> _Vxi11Instrument:
        if self._instrument is None:
            raise TransportError(f"VXI-11 transport to {self._host} is not open")
        return self._instrument
