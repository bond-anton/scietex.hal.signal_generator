"""Vxi11Transport with ``vxi11.Instrument`` replaced by a recording stub.

No hardware and no ``python-vxi11`` install are needed: a fake module is placed
in ``sys.modules`` so the lazy import inside the transport resolves to the stub.
"""

from __future__ import annotations

import sys
import threading
import types

import pytest

from scietex.hal.signal_generator.base.errors import TransportError
from scietex.hal.signal_generator.transport import ScpiClient, Vxi11Transport

IDENTITY = "UNI-T Technologies,UTG4162A,AWG4324360006,V2.00.0013"


class FakeVxi11Error(Exception):
    """Stand-in for ``vxi11.Vxi11Exception``."""


class FakeInstrument:
    """Records construction arguments, thread hops and bytes."""

    instances: list[FakeInstrument] = []

    def __init__(
        self,
        host: str,
        name: str | None = None,
        client_id: int | None = None,
        term_char: str | None = None,
    ) -> None:
        self.host = host
        self.name = name
        self.client_id = client_id
        self.term_char = term_char
        self.timeout: float | None = None
        self.responses: list[bytes] = []
        self.written: list[bytes] = []
        self.close_calls = 0
        self.write_error: Exception | None = None
        self.init_thread = threading.current_thread()
        FakeInstrument.instances.append(self)

    def write_raw(self, data: bytes) -> int:
        self.write_thread = threading.current_thread()
        if self.write_error is not None:
            raise self.write_error
        self.written.append(data)
        return len(data)

    def read_raw(self) -> bytes:
        self.read_thread = threading.current_thread()
        return self.responses.pop(0)

    def close(self) -> None:
        self.close_calls += 1
        self.close_thread = threading.current_thread()


@pytest.fixture
def fake_vxi11(monkeypatch: pytest.MonkeyPatch) -> types.SimpleNamespace:
    FakeInstrument.instances = []
    module = types.SimpleNamespace(
        Instrument=FakeInstrument,
        Vxi11Exception=FakeVxi11Error,
    )
    monkeypatch.setitem(sys.modules, "vxi11", module)
    return module


async def test_query_passes_term_char_none_and_uses_thread_hops(
    fake_vxi11: types.SimpleNamespace,
) -> None:
    transport = Vxi11Transport("192.0.2.10", command_timeout_s=1.25)
    async with ScpiClient(transport) as client:
        instrument = FakeInstrument.instances[0]
        instrument.responses.append((IDENTITY + "\r\n").encode("ascii"))
        assert await client.query("*IDN?") == IDENTITY

    assert instrument.host == "192.0.2.10"
    assert instrument.term_char is None
    assert instrument.timeout == 1.25
    assert instrument.written == [b"*IDN?\n"]
    assert instrument.close_calls == 1

    main = threading.main_thread()
    assert instrument.init_thread is not main
    assert instrument.write_thread is not main
    assert instrument.read_thread is not main
    assert instrument.close_thread is not main


async def test_open_is_idempotent_and_close_does_not_repeat(
    fake_vxi11: types.SimpleNamespace,
) -> None:
    transport = Vxi11Transport("192.0.2.10")
    await transport.open()
    await transport.open()
    await transport.close()
    await transport.close()

    assert len(FakeInstrument.instances) == 1
    assert FakeInstrument.instances[0].close_calls == 1


async def test_backend_os_error_becomes_a_transport_error(
    fake_vxi11: types.SimpleNamespace,
) -> None:
    transport = Vxi11Transport("192.0.2.10")
    await transport.open()
    FakeInstrument.instances[0].write_error = OSError("link down")

    with pytest.raises(TransportError, match="link down"):
        await transport.write(b"*IDN?\n")


async def test_backend_vxi11_error_becomes_a_transport_error(
    fake_vxi11: types.SimpleNamespace,
) -> None:
    transport = Vxi11Transport("192.0.2.10")
    await transport.open()
    FakeInstrument.instances[0].write_error = FakeVxi11Error("bad RPC")

    with pytest.raises(TransportError, match="bad RPC"):
        await transport.write(b"*IDN?\n")


async def test_traffic_before_open_is_a_transport_error() -> None:
    transport = Vxi11Transport("192.0.2.10")

    with pytest.raises(TransportError, match="not open"):
        await transport.read()


async def test_missing_python_vxi11_names_the_extra(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "vxi11", None)
    transport = Vxi11Transport("192.0.2.10")

    with pytest.raises(ImportError, match=r"scietex\.hal\.signal_generator\[vxi11\]"):
        await transport.open()
