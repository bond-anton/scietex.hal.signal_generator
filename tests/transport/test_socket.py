"""SocketTransport against an in-process asyncio SCPI server."""

import pytest

from scietex.hal.signal_generator.base.errors import ScpiCommandError, TransportError
from scietex.hal.signal_generator.transport import ScpiClient, SocketTransport
from tests.fake_server import FakeScpiServer

IDENTITY = "UNI-T Technologies,UTG4162A,AWG4324360006,V2.00.0013"
RESPONSES = {
    "*IDN?": IDENTITY,
    ":SYST:ERR?": '0,"No error"',
}


async def test_socket_round_trip_through_the_scpi_client() -> None:
    async with FakeScpiServer(RESPONSES) as server:
        transport = SocketTransport(
            "127.0.0.1", port=server.port, command_timeout_s=2.0
        )
        async with ScpiClient(transport) as client:
            assert await client.query("*IDN?") == IDENTITY
            assert (await client.check_error()).code == 0

        assert server.received == ["*IDN?", ":SYST:ERR?"]


async def test_read_returns_one_framed_message() -> None:
    async with FakeScpiServer(RESPONSES) as server:
        transport = SocketTransport("127.0.0.1", port=server.port)
        await transport.open()
        try:
            await transport.write(b"*IDN?\n")
            data = await transport.read()
        finally:
            await transport.close()

    assert data == IDENTITY.encode("ascii") + b"\r\n"


async def test_unknown_command_is_reported_through_the_error_queue() -> None:
    async with FakeScpiServer({}) as server:
        transport = SocketTransport("127.0.0.1", port=server.port)
        async with ScpiClient(transport) as client:
            await client.write(":CHANnel1:BOGUS?")
            with pytest.raises(ScpiCommandError) as caught:
                await client.check_error(":CHANnel1:BOGUS?")

    assert caught.value.code == -113
    assert caught.value.command == ":CHANnel1:BOGUS?"


async def test_traffic_before_open_is_a_transport_error() -> None:
    transport = SocketTransport("127.0.0.1", port=5025)

    with pytest.raises(TransportError, match="not open"):
        await transport.write(b"*IDN?\n")
    with pytest.raises(TransportError, match="not open"):
        await transport.read()


async def test_close_is_idempotent() -> None:
    async with FakeScpiServer(RESPONSES) as server:
        transport = SocketTransport("127.0.0.1", port=server.port)
        await transport.open()
        await transport.close()
        await transport.close()
