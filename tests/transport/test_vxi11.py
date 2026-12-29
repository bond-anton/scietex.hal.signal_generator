"""Vxi11Transport with ``scietex.vxi11.Vxi11Device`` replaced by an async stub.

No hardware and no ``scietex.vxi11`` install are needed: a fake module is placed
in ``sys.modules`` so the lazy import inside the transport resolves to the stub.
"""

from __future__ import annotations

import asyncio
import sys
import types
from collections import deque

import pytest

from scietex.hal.signal_generator.base.errors import TransportError
from scietex.hal.signal_generator.transport import ScpiClient, Vxi11Transport

IDENTITY = "UNI-T Technologies,UTG4162A,AWG4324360006,V2.00.0013"


class FakeVxi11Error(Exception):
    """Stand-in for ``scietex.vxi11.Vxi11Error``."""


class FakeRpcError(FakeVxi11Error):
    """Stand-in for ``scietex.vxi11.RpcError``."""


class FakeVxi11DeviceError(FakeVxi11Error):
    """Stand-in for ``scietex.vxi11.Vxi11DeviceError``."""


class FakeDevice:
    """Records construction arguments and bytes, async like the real backend."""

    instances: list[FakeDevice] = []

    def __init__(  # noqa: PLR0913 - mirrors the real Vxi11Device signature
        self,
        host: str,
        device: str = "inst0",
        *,
        timeout: float = 10.0,
        lock_timeout: float = 10.0,
        client_id: int | None = None,
        portmapper_port: int = 111,
    ) -> None:
        self.host = host
        self.device = device
        self.timeout = timeout
        self.lock_timeout = lock_timeout
        self.client_id = client_id
        self.portmapper_port = portmapper_port
        self.is_open = False
        self.responses: deque[bytes] = deque()
        self.written: list[bytes] = []
        self.open_calls = 0
        self.close_calls = 0
        self.open_error: Exception | None = None
        self.write_error: Exception | None = None
        self.read_error: Exception | None = None
        self.close_error: Exception | None = None
        FakeDevice.instances.append(self)

    async def open(self) -> None:
        self.open_calls += 1
        if self.open_error is not None:
            raise self.open_error
        self.is_open = True

    async def close(self) -> None:
        self.close_calls += 1
        self.is_open = False
        if self.close_error is not None:
            raise self.close_error

    async def write(self, data: bytes) -> None:
        if self.write_error is not None:
            raise self.write_error
        self.written.append(data)

    async def read(self, *, max_bytes: int | None = None) -> bytes:
        if self.read_error is not None:
            raise self.read_error
        return self.responses.popleft()


@pytest.fixture
def fake_vxi11(monkeypatch: pytest.MonkeyPatch) -> types.SimpleNamespace:
    FakeDevice.instances = []
    module = types.SimpleNamespace(
        Vxi11Device=FakeDevice,
        Vxi11Error=FakeVxi11Error,
        RpcError=FakeRpcError,
        Vxi11DeviceError=FakeVxi11DeviceError,
    )
    monkeypatch.setitem(sys.modules, "scietex.vxi11", module)
    return module


async def test_query_passes_host_device_and_timeouts(
    fake_vxi11: types.SimpleNamespace,
) -> None:
    transport = Vxi11Transport("192.0.2.10", command_timeout_s=1.25)
    async with ScpiClient(transport) as client:
        device = FakeDevice.instances[0]
        device.responses.append((IDENTITY + "\r\n").encode("ascii"))
        assert await client.query("*IDN?") == IDENTITY

    assert device.host == "192.0.2.10"
    assert device.device == "inst0"
    assert device.timeout == 1.25
    assert device.lock_timeout == 1.25
    assert device.written == [b"*IDN?\n"]
    assert device.open_calls == 1
    assert device.close_calls == 1
    assert not device.is_open


async def test_custom_device_is_forwarded(
    fake_vxi11: types.SimpleNamespace,
) -> None:
    transport = Vxi11Transport("192.0.2.10", device="inst2")
    await transport.open()

    assert FakeDevice.instances[0].device == "inst2"


async def test_open_is_idempotent_and_close_does_not_repeat(
    fake_vxi11: types.SimpleNamespace,
) -> None:
    transport = Vxi11Transport("192.0.2.10")
    await transport.open()
    await transport.open()
    await transport.close()
    await transport.close()

    assert len(FakeDevice.instances) == 1
    assert FakeDevice.instances[0].open_calls == 1
    assert FakeDevice.instances[0].close_calls == 1


@pytest.mark.parametrize(
    "error",
    [
        OSError("link down"),
        FakeVxi11Error("bad RPC"),
        FakeRpcError("rpc failure"),
        FakeVxi11DeviceError("device failure"),
        asyncio.TimeoutError(),
    ],
)
async def test_backend_errors_become_transport_errors(
    fake_vxi11: types.SimpleNamespace,
    error: Exception,
) -> None:
    transport = Vxi11Transport("192.0.2.10")
    await transport.open()
    device = FakeDevice.instances[0]
    device.write_error = error
    device.read_error = error

    with pytest.raises(
        TransportError, match="VXI-11 write to 192.0.2.10 failed"
    ) as write_info:
        await transport.write(b"*IDN?\n")
    assert str(error) in str(write_info.value)
    with pytest.raises(
        TransportError, match="VXI-11 read from 192.0.2.10 failed"
    ) as read_info:
        await transport.read()
    assert str(error) in str(read_info.value)


async def test_failed_open_is_a_transport_error_and_stays_closed(
    fake_vxi11: types.SimpleNamespace,
) -> None:
    def failing_device(*args: object, **kwargs: object) -> FakeDevice:
        device = FakeDevice(*args, **kwargs)  # type: ignore[arg-type]
        device.open_error = OSError("unreachable")
        return device

    fake_vxi11.Vxi11Device = failing_device
    transport = Vxi11Transport("192.0.2.10")
    with pytest.raises(TransportError, match="cannot open VXI-11 link"):
        await transport.open()

    with pytest.raises(TransportError, match="not open"):
        await transport.write(b"*IDN?\n")
    await transport.close()
    assert FakeDevice.instances[0].close_calls == 0


async def test_traffic_before_open_is_a_transport_error() -> None:
    transport = Vxi11Transport("192.0.2.10")

    with pytest.raises(TransportError, match="not open"):
        await transport.read()
    with pytest.raises(TransportError, match="not open"):
        await transport.write(b"*IDN?\n")


async def test_missing_scietex_vxi11_names_the_extra(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "scietex.vxi11", None)
    transport = Vxi11Transport("192.0.2.10")

    with pytest.raises(ImportError, match=r"scietex\.hal\.signal_generator\[vxi11\]"):
        await transport.open()


async def test_close_suppresses_backend_errors(
    fake_vxi11: types.SimpleNamespace,
) -> None:
    transport = Vxi11Transport("192.0.2.10")
    await transport.open()
    FakeDevice.instances[0].close_error = FakeVxi11Error("close failed")

    await transport.close()

    with pytest.raises(TransportError, match="not open"):
        await transport.read()
