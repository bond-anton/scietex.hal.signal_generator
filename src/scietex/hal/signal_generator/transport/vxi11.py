"""The default transport: VXI-11 over ``scietex.vxi11``.

``scietex.vxi11`` is async-native, so every device call runs on the event loop
with no thread hops. One VXI-11 RPC is in flight per call; serialization across
a request/response pair is the :class:`~.scpi.ScpiClient` lock's job. The
per-operation timeout and lock timeout are passed to the device constructor, so
a stuck RPC fails inside the backend instead of pinning a worker thread.

Writes are sent verbatim: the backend appends no terminator and the
:class:`~.scpi.ScpiClient` appends ``"\\n"`` itself.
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
    """Import ``scietex.vxi11`` or fail with the exact install command."""
    try:
        return importlib.import_module("scietex.vxi11")
    except ImportError as exc:
        raise ImportError(
            f"the VXI-11 transport requires scietex.vxi11; install it with "
            f"{_INSTALL_HINT}"
        ) from exc


class _Vxi11Device(Protocol):
    """The ``scietex.vxi11.Vxi11Device`` surface this transport drives."""

    @property
    def is_open(self) -> bool: ...

    async def open(self) -> None: ...

    async def close(self) -> None: ...

    async def write(self, data: bytes) -> None: ...

    async def read(self, *, max_bytes: int | None = None) -> bytes: ...


class Vxi11Transport:
    """A VXI-11 byte pipe driven by the native-async ``scietex.vxi11`` client.

    Args:
        host: Instrument address or hostname.
        command_timeout_s: Instrument timeout in seconds, applied to both the
            VXI-11 call and the lock request in the backend.
        device: VXI-11 device name on the instrument, ``inst0`` by default.
    """

    def __init__(
        self,
        host: str,
        command_timeout_s: float = 2.0,
        *,
        device: str = "inst0",
    ) -> None:
        self._host = host
        self._command_timeout_s = command_timeout_s
        self._device_name = device
        self._device: _Vxi11Device | None = None
        self._backend_error: type[Exception] = OSError

    async def open(self) -> None:
        """Create the device link. A no-op while already open."""
        if self._device is not None:
            return
        module = _require_vxi11()
        try:
            device = module.Vxi11Device(
                self._host,
                device=self._device_name,
                timeout=self._command_timeout_s,
                lock_timeout=self._command_timeout_s,
            )
            await device.open()
        except (OSError, asyncio.TimeoutError, module.Vxi11Error) as exc:
            raise TransportError(
                f"cannot open VXI-11 link to {self._host}: {exc}"
            ) from exc
        self._backend_error = module.Vxi11Error
        self._device = device

    async def write(self, data: bytes) -> None:
        """Send ``data`` verbatim through the VXI-11 device."""
        device = self._require_open()
        try:
            await device.write(data)
        except (OSError, asyncio.TimeoutError, self._backend_error) as exc:
            raise TransportError(f"VXI-11 write to {self._host} failed: {exc}") from exc

    async def read(self) -> bytes:
        """Return one response message from the VXI-11 device."""
        device = self._require_open()
        try:
            return await device.read()
        except (OSError, asyncio.TimeoutError, self._backend_error) as exc:
            raise TransportError(
                f"VXI-11 read from {self._host} failed: {exc}"
            ) from exc

    async def close(self) -> None:
        """Close the link. Safe to call more than once."""
        device = self._device
        self._device = None
        if device is None:
            return
        # The link is already gone; a failed close leaves nothing to retry.
        with contextlib.suppress(OSError, asyncio.TimeoutError, self._backend_error):
            await device.close()

    def _require_open(self) -> _Vxi11Device:
        if self._device is None:
            raise TransportError(f"VXI-11 transport to {self._host} is not open")
        return self._device
