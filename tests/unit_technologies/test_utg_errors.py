"""Error paths and wire-hygiene checks for the UTG4162A driver."""

from __future__ import annotations

import re

import pytest

from scietex.hal.signal_generator.base.capabilities import (
    ModulationSource,
    TriggerSource,
    Waveform,
)
from scietex.hal.signal_generator.base.errors import (
    ScpiCommandError,
    TransportError,
)
from scietex.hal.signal_generator.unit_technologies.utg4000a import UTG4162A
from tests.unit_technologies.fake_generator import FakeGeneratorTransport


class FailingTransport:
    """A transport whose byte pipe is already broken on first use."""

    async def open(self) -> None:
        return None

    async def write(self, data: bytes) -> None:
        raise OSError("socket closed")

    async def read(self) -> bytes:
        raise OSError("socket closed")

    async def close(self) -> None:
        return None


def _header(command: str) -> str:
    return command.split(" ", 1)[0].rstrip("?").upper()


def _forbidden(command: str) -> list[str]:
    header = _header(command)
    violations: list[str] = []
    if header == ":SOURCE" or header.startswith(":SOURCE:"):
        violations.append(":SOURce")
    if re.fullmatch(r":CHANNEL\d+:FREQUENCY", header):
        violations.append(":CHANnel{n}:FREQuency")
    if header == ":OUTPUT:STATE" or re.fullmatch(r":OUTPUT\d+:STATE", header):
        violations.append(":OUTPut{n}:STATe")
    if header in {"*OPC", "*ESR", "*STB"}:
        violations.append(header)
    if header == ":SYSTEM:VERS":
        violations.append(":SYSTem:VERS?")
    if header == ":DATA" or header.startswith(":DATA:"):
        violations.append(":DATA")
    return violations


async def test_a_scripted_error_queue_entry_becomes_a_scpi_command_error() -> None:
    fake = FakeGeneratorTransport()
    fake.script_error(-222, "Data out of range")
    async with UTG4162A(transport=fake) as gen:
        with pytest.raises(ScpiCommandError) as caught:
            await gen.set_amplitude(1, 2.0)

    assert caught.value.code == -222
    assert caught.value.message == "Data out of range"
    assert caught.value.command == ":CHANnel1:BASE:AMPLitude 2"


async def test_a_transport_oserror_surfaces_as_a_transport_error() -> None:
    async with UTG4162A(transport=FailingTransport()) as gen:
        with pytest.raises(TransportError):
            await gen.get_frequency_hz(1)


async def test_the_error_queue_reads_back_clean() -> None:
    async with UTG4162A(transport=FakeGeneratorTransport()) as gen:
        error = await gen.read_error()
        drained = await gen.drain_errors()

    assert error.code == 0
    assert error.is_error is False
    assert drained == ()


async def test_no_forbidden_command_reaches_the_wire() -> None:
    fake = FakeGeneratorTransport()
    async with UTG4162A(transport=fake) as gen:
        await gen.read_state()
        await gen.set_output_enabled(1, False)
        await gen.set_output_sync(True)
        await gen.set_waveform(2, Waveform.SINE)
        await gen.set_modulation_source(1, ModulationSource.INTERNAL)
        await gen.set_trigger_source(1, TriggerSource.INTERNAL)
        await gen.set_period_s(2, 1e-6)

    offenders = {
        command: _forbidden(command) for command in fake.commands if _forbidden(command)
    }
    assert offenders == {}
    # The sweep is real: the legitimate modulation and trigger leaves share the
    # ``SOURce`` mnemonic, so the prefix test above is what must reject nothing.
    assert any(":SOURce" in command for command in fake.commands)
