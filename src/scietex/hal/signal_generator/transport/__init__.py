"""Transport adapters and the SCPI framing client.

Importing this package never imports an optional backend: ``vxi11`` and
``pyvisa`` are loaded when a transport is opened, so the base install works
without either extra.
"""

from .protocol import ScpiTransport
from .scpi import ScpiClient
from .socket import SocketTransport
from .visa import VisaTransport
from .vxi11 import Vxi11Transport

__all__ = [
    "ScpiClient",
    "ScpiTransport",
    "SocketTransport",
    "VisaTransport",
    "Vxi11Transport",
    "open_transport",
]


def open_transport(
    kind: str,
    host: str,
    *,
    port: int = 5025,
    timeout: float = 2.0,
    backend: str = "@py",
) -> ScpiTransport:
    """Build an unopened transport for ``kind``.

    Args:
        kind: ``"vxi11"`` (default for the bench unit), ``"socket"`` for a raw
            5025 endpoint, or ``"visa"`` for the pyvisa extra.
        host: Instrument address. For ``"visa"`` a full resource name such as
            ``TCPIP0::host::INSTR`` is accepted and used verbatim.
        port: TCP port for the socket transport.
        timeout: Per-operation timeout in seconds.
        backend: pyvisa backend, used only by the VISA transport.

    Raises:
        ValueError: ``kind`` is not a known transport.

    The caller awaits ``transport.open()``; construction never touches the
    network, so a driver can build its transport before an event loop is busy.
    """
    normalized = kind.lower()
    if normalized == "vxi11":
        return Vxi11Transport(host, command_timeout_s=timeout)
    if normalized == "socket":
        return SocketTransport(host, port=port, command_timeout_s=timeout)
    if normalized == "visa":
        resource = host if "::" in host else VisaTransport.tcpip(host)
        return VisaTransport(resource, command_timeout_s=timeout, backend=backend)
    raise ValueError(
        f"unknown transport {kind!r}; expected 'vxi11', 'socket' or 'visa'"
    )
