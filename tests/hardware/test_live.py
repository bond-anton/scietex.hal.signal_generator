"""Read-mostly tests against the live UTG4162A on the bench.

Every test is opt-in via ``RUN_HARDWARE_TESTS=1``. The suite only writes values
it has just read back, so a run leaves the instrument in the state it found it.
No test resets, clears, saves or recalls the device.
"""

from __future__ import annotations

import os

import pytest

from scietex.hal.signal_generator import UTG4162A, SignalGeneratorProtocol

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_HARDWARE_TESTS") != "1",
    reason="hardware tests are opt-in; set RUN_HARDWARE_TESTS=1",
)

EXPECTED_MODEL = "UTG4162A"
EXPECTED_SERIAL = "AWG4324360006"


@pytest.fixture(scope="module", autouse=True)
async def error_queue_clean(generator: SignalGeneratorProtocol):
    """Require an empty SCPI error queue before and after the live tests."""
    assert await generator.drain_errors() == ()
    yield
    assert await generator.drain_errors() == ()


async def test_open_signal_generator_end_to_end(
    generator: SignalGeneratorProtocol, host: str
) -> None:
    """The registry-constructed driver connects, queries and is the bench model."""
    assert isinstance(generator, UTG4162A)
    assert generator.host == host
    identity = await generator.identify()
    assert identity.model == EXPECTED_MODEL


async def test_identify(generator: SignalGeneratorProtocol) -> None:
    identity = await generator.identify()

    assert identity.model == EXPECTED_MODEL
    assert identity.serial == EXPECTED_SERIAL


async def test_read_system_info(generator: SignalGeneratorProtocol) -> None:
    info = await generator.read_system_info()

    assert info.raw
    assert info.firmware
    assert info.family == "UTG4000"


@pytest.mark.parametrize("channel", [1, 2])
async def test_read_state_channel_has_carrier_fields(
    generator: SignalGeneratorProtocol, channel: int
) -> None:
    state = await generator.read_state(channel)

    assert [entry.channel for entry in state.channels] == [channel]
    channel_state = state.channels[0]
    assert channel_state.carrier.frequency_hz is not None
    assert channel_state.carrier.amplitude is not None
    assert channel_state.carrier.amplitude_unit is not None
    assert channel_state.carrier.waveform is not None
    assert channel_state.output.enabled is not None


async def test_read_state_returns_both_channels(
    generator: SignalGeneratorProtocol,
) -> None:
    state = await generator.read_state()

    assert [entry.channel for entry in state.channels] == [1, 2]
    assert state.identity is not None
    assert state.identity.model == EXPECTED_MODEL
    assert state.system is not None


async def test_frequency_round_trip_is_idempotent(
    generator: SignalGeneratorProtocol,
) -> None:
    original = await generator.get_frequency_hz(1)

    await generator.set_frequency_hz(1, original)

    assert await generator.get_frequency_hz(1) == pytest.approx(original, rel=1e-9)


async def test_amplitude_round_trip_is_idempotent(
    generator: SignalGeneratorProtocol,
) -> None:
    original = await generator.get_amplitude(1)

    await generator.set_amplitude(1, original)

    assert await generator.get_amplitude(1) == pytest.approx(original, rel=1e-9)


async def test_output_enabled_round_trip_is_idempotent(
    generator: SignalGeneratorProtocol,
) -> None:
    original = await generator.get_output_enabled(1)

    await generator.set_output_enabled(1, original)

    assert await generator.get_output_enabled(1) is original
