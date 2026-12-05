"""Optional pyvisa transport.

``pyvisa`` is a synchronous library, so every call runs in a worker thread,
exactly like the VXI-11 adapter. The package-wide timeout is in seconds;
pyvisa's own ``timeout`` is milliseconds, so it is multiplied on the way in.

Install the extra with ``pip install 'scietex.hal.signal_generator[visa]'``.
"""

from __future__ import annotations

import asyncio
import contextlib
import importlib
from types import ModuleType
from typing import Protocol

from ..base.errors import TransportError

_INSTALL_HINT = "pip install 'scietex.hal.signal_generator[visa]'"


def _require_pyvisa() -> ModuleType:
    """Import ``pyvisa`` or fail with the exact install command."""
    try:
        return importlib.import_module("pyvisa")
    except ImportError as exc:
        raise ImportError(
            f"the VISA transport requires pyvisa; install it with {_INSTALL_HINT}"
        ) from exc


class _VisaResource(Protocol):
    """The ``pyvisa.Resource`` surface this transport drives."""

    timeout: int
    write_termination: str
    read_termination: str

    def write_raw(self, data: bytes) -> int: ...

    def read_raw(self) -> bytes: ...

    def close(self) -> None: ...


class _VisaManager(Protocol):
    """The ``pyvisa.ResourceManager`` surface this transport drives."""

    def open_resource(self, resource: str) -> _VisaResource: ...

    def close(self) -> None: ...


def _configure(resource: _VisaResource, timeout_ms: int) -> None:
    """Apply timeout and terminators; pyvisa attributes can hit the driver."""
    resource.timeout = timeout_ms
    resource.write_termination = "\n"
    resource.read_termination = "\r\n"


class VisaTransport:
    """A VXI-11/VISA byte pipe backed by ``pyvisa``.

    Args:
        resource: A VISA resource name such as ``TCPIP0::host::INSTR``; use
            :meth:`tcpip` to build one from a bare host.
        command_timeout_s: Timeout in seconds; converted to pyvisa's ms.
        backend: The pyvisa backend, ``"@py"`` for the pure-Python one so
            neither NI-VISA nor a vendor runtime is required.
    """

    def __init__(
        self,
        resource: str,
        command_timeout_s: float = 2.0,
        *,
        backend: str = "@py",
    ) -> None:
        self._resource_name = resource
        self._command_timeout_s = command_timeout_s
        self._backend = backend
        self._resource: _VisaResource | None = None
        self._manager: _VisaManager | None = None

    @classmethod
    def tcpip(cls, host: str) -> str:
        """Build the VXI-11 resource name for a bare host."""
        return f"TCPIP0::{host}::INSTR"

    async def open(self) -> None:
        """Open the resource and pin its terminations and timeout."""
        if self._resource is not None:
            return
        pyvisa = _require_pyvisa()
        try:
            manager = await asyncio.to_thread(pyvisa.ResourceManager, self._backend)
            resource = await asyncio.to_thread(
                manager.open_resource, self._resource_name
            )
        except OSError as exc:
            raise TransportError(
                f"cannot open VISA resource {self._resource_name!r}: {exc}"
            ) from exc
        timeout_ms = int(self._command_timeout_s * 1000)
        await asyncio.to_thread(_configure, resource, timeout_ms)
        self._manager = manager
        self._resource = resource

    async def write(self, data: bytes) -> None:
        """Send ``data`` verbatim through ``write_raw``."""
        resource = self._require_open()
        try:
            await asyncio.to_thread(resource.write_raw, data)
        except OSError as exc:
            raise TransportError(
                f"VISA write to {self._resource_name!r} failed: {exc}"
            ) from exc

    async def read(self) -> bytes:
        """Return one response message from ``read_raw``."""
        resource = self._require_open()
        try:
            return await asyncio.to_thread(resource.read_raw)
        except OSError as exc:
            raise TransportError(
                f"VISA read from {self._resource_name!r} failed: {exc}"
            ) from exc

    async def close(self) -> None:
        """Close the resource and its resource manager."""
        resource = self._resource
        manager = self._manager
        self._resource = None
        self._manager = None
        if resource is not None:
            # The session is already gone; close must stay best-effort.
            with contextlib.suppress(OSError):
                await asyncio.to_thread(resource.close)
        if manager is not None:
            with contextlib.suppress(OSError):
                await asyncio.to_thread(manager.close)

    def _require_open(self) -> _VisaResource:
        if self._resource is None:
            raise TransportError(
                f"VISA transport for {self._resource_name!r} is not open"
            )
        return self._resource
