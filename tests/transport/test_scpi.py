"""ScpiClient framing, serialization and error-queue behaviour."""

import asyncio

import pytest

from scietex.hal.signal_generator.base.errors import (
    ScpiCommandError,
    ScpiParseError,
    TransportError,
)
from scietex.hal.signal_generator.transport import ScpiClient, ScpiTransport
from tests.fakes import ScriptedScpiTransport


def test_the_scripted_fake_satisfies_the_transport_protocol() -> None:
    assert isinstance(ScriptedScpiTransport(), ScpiTransport)


async def test_query_sends_one_newline_and_strips_the_response() -> None:
    transport = ScriptedScpiTransport({"*IDN?": "UNI-T,UTG4162A,1,V2.00.0013"})
    async with ScpiClient(transport) as client:
        identity = await client.query("*IDN?")

    assert identity == "UNI-T,UTG4162A,1,V2.00.0013"
    assert transport.writes == [b"*IDN?\n"]


async def test_write_sends_exactly_one_newline() -> None:
    transport = ScriptedScpiTransport()
    client = ScpiClient(transport)
    await client.write(":CHANnel1:OUTPut ON")

    assert transport.writes == [b":CHANnel1:OUTPut ON\n"]


async def test_query_float_delegates_to_the_parsing_helper() -> None:
    transport = ScriptedScpiTransport({":FREQ?": "+1.000000E+03"})
    client = ScpiClient(transport)

    assert await client.query_float(":FREQ?") == 1000.0


async def test_check_error_returns_the_empty_queue_entry() -> None:
    transport = ScriptedScpiTransport({":SYST:ERR?": '0,"No error"'})
    client = ScpiClient(transport)

    error = await client.check_error()

    assert error.code == 0
    assert error.is_error is False
    assert transport.writes == [b":SYST:ERR?\n"]


async def test_check_error_raises_and_names_the_offending_command() -> None:
    transport = ScriptedScpiTransport({":SYST:ERR?": '-113,"Undefined header"'})
    client = ScpiClient(transport)

    with pytest.raises(ScpiCommandError) as caught:
        await client.check_error(":CHANnel1:BOGUS?")

    assert caught.value.code == -113
    assert caught.value.message == "Undefined header"
    assert caught.value.command == ":CHANnel1:BOGUS?"


async def test_check_error_rejects_a_malformed_error_response() -> None:
    transport = ScriptedScpiTransport({":SYST:ERR?": "Undefined header"})
    client = ScpiClient(transport)

    with pytest.raises(ScpiParseError) as caught:
        await client.check_error()

    assert caught.value.raw == "Undefined header"


async def test_drain_errors_returns_every_queued_error_until_zero() -> None:
    queue = iter(
        [
            '-113,"Undefined header"',
            '-222,"Data out of range"',
            '0,"No error"',
        ]
    )
    transport = ScriptedScpiTransport(handler=lambda command: next(queue))
    client = ScpiClient(transport)

    errors = await client.drain_errors()

    assert [error.code for error in errors] == [-113, -222]
    assert transport.writes == [b":SYST:ERR?\n"] * 3


async def test_write_polls_the_error_queue_when_checking_is_enabled() -> None:
    transport = ScriptedScpiTransport(
        {
            ":CHANnel1:OUTPut ON": "",
            ":SYST:ERR?": '-113,"Undefined header"',
        }
    )
    client = ScpiClient(transport, check_errors=True)

    with pytest.raises(ScpiCommandError) as caught:
        await client.write(":CHANnel1:OUTPut ON")

    assert caught.value.command == ":CHANnel1:OUTPut ON"
    assert transport.writes == [
        b":CHANnel1:OUTPut ON\n",
        b":SYST:ERR?\n",
    ]


async def test_write_does_not_poll_the_queue_by_default() -> None:
    transport = ScriptedScpiTransport()
    client = ScpiClient(transport)

    await client.write(":CHANnel1:OUTPut ON")

    assert transport.writes == [b":CHANnel1:OUTPut ON\n"]


async def test_concurrent_queries_cannot_interleave_request_and_response() -> None:
    class PairingTransport:
        """Echoes the command and flags any overlap of two requests."""

        def __init__(self) -> None:
            self._pending: list[str] = []
            self.interleaved = False

        async def open(self) -> None:
            return None

        async def write(self, data: bytes) -> None:
            self._pending.append(data.decode("ascii").strip())
            await asyncio.sleep(0)
            if len(self._pending) > 1:
                self.interleaved = True

        async def read(self) -> bytes:
            await asyncio.sleep(0)
            command = self._pending.pop(0)
            return f"{command}\r\n".encode("ascii")

        async def close(self) -> None:
            return None

    transport = PairingTransport()
    client = ScpiClient(transport)

    results = await asyncio.gather(client.query("ALPHA?"), client.query("BETA?"))

    assert transport.interleaved is False
    assert results == ["ALPHA?", "BETA?"]


async def test_timeout_is_reported_as_a_transport_error_naming_the_command() -> None:
    class SlowTransport:
        async def open(self) -> None:
            return None

        async def write(self, data: bytes) -> None:
            await asyncio.sleep(1.0)

        async def read(self) -> bytes:
            return b"\r\n"

        async def close(self) -> None:
            return None

    client = ScpiClient(SlowTransport(), timeout=0.01)

    with pytest.raises(TransportError) as caught:
        await client.write("*IDN?")

    assert "*IDN?" in str(caught.value)


async def test_os_error_is_reported_as_a_transport_error() -> None:
    class BrokenTransport(ScriptedScpiTransport):
        async def write(self, data: bytes) -> None:
            raise OSError("pipe closed")

    client = ScpiClient(BrokenTransport())

    with pytest.raises(TransportError, match="pipe closed"):
        await client.write("*IDN?")


async def test_the_context_manager_opens_and_closes_the_transport() -> None:
    transport = ScriptedScpiTransport({"*IDN?": "device"})

    async with ScpiClient(transport) as client:
        assert transport.opened is True
        assert await client.query("*IDN?") == "device"

    assert transport.closed is True
    assert transport.close_calls == 1
