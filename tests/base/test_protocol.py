"""Tests for the async driver contract and its no-op base."""

import inspect
from collections.abc import Sequence

import pytest

from scietex.hal.signal_generator.base.capabilities import (
    Access,
    AmplitudeCapabilities,
    AmplitudeUnit,
    CarrierCapabilities,
    ModulationCapabilities,
    ModulationType,
    OutputCapabilities,
    SignalGeneratorCapabilities,
    Waveform,
)
from scietex.hal.signal_generator.base.errors import UnsupportedCapabilityError
from scietex.hal.signal_generator.base.protocol import (
    BaseSignalGenerator,
    SignalGeneratorProtocol,
)


class FakeGenerator(BaseSignalGenerator):
    """Minimal driver: declares a capability set, implements nothing on the bus."""

    label = "fake"
    display_name = "FakeGenerator"
    capabilities = SignalGeneratorCapabilities(
        channel_count=2,
        carrier=CarrierCapabilities(
            waveforms=(Waveform.SINE,),
            amplitude=AmplitudeCapabilities(
                units=(AmplitudeUnit.VPP,), access=Access(read=True, write=True)
            ),
            phase_deg=(0.0, 360.0),
            access=Access(read=True, write=True),
        ),
        output=OutputCapabilities(
            enabled=Access(read=True, write=True),
            sync=Access(read=True),
        ),
        modulation=ModulationCapabilities(
            types=(ModulationType.FSK,), access=Access(read=True, write=True)
        ),
    )


class ConnectedGenerator(FakeGenerator):
    """Tracks the lifecycle calls made by the context manager."""

    def __init__(self) -> None:
        self.connected = False
        self.closed = False

    async def connect(self) -> bool:
        self.connected = True
        return True

    async def close(self) -> None:
        self.closed = True


def test_protocol_is_runtime_checkable() -> None:
    assert getattr(SignalGeneratorProtocol, "_is_runtime_protocol", False) is True
    assert isinstance(FakeGenerator(), SignalGeneratorProtocol)


def test_unrelated_object_is_not_a_signal_generator() -> None:
    assert not isinstance(object(), SignalGeneratorProtocol)


def test_protocol_declares_coroutine_methods() -> None:
    assert inspect.iscoroutinefunction(SignalGeneratorProtocol.get_frequency_hz)
    assert inspect.iscoroutinefunction(SignalGeneratorProtocol.read_state)
    assert inspect.iscoroutinefunction(SignalGeneratorProtocol.upload_arb)


def test_base_defaults_support_nothing() -> None:
    generator = BaseSignalGenerator()

    assert generator.label == "signal_generator"
    assert generator.display_name == "signal generator"
    assert generator.capabilities.channel_count == 0
    for name in (
        "supports_carrier",
        "supports_output",
        "supports_sync",
        "supports_high_z",
        "supports_invert",
        "supports_sweep",
        "supports_trigger",
    ):
        assert getattr(generator, name) is False


def test_capability_flags_derive_from_the_capability_set() -> None:
    generator = FakeGenerator()

    assert generator.supports_carrier is True
    assert generator.can_set_carrier is True
    assert generator.supports_frequency is True
    assert generator.can_set_frequency is True
    assert generator.supports_amplitude is True
    assert generator.supports_amplitude_unit is True
    assert generator.supports_phase is True
    assert generator.supports_duty is False
    assert generator.can_set_duty is False
    assert generator.supports_output is True
    assert generator.supports_sync is True
    assert generator.can_set_sync is False
    assert generator.supports_high_z is False
    assert generator.supports_invert is False
    assert generator.supports_modulation is True
    assert generator.supports_fsk is True
    assert generator.supports_psk is False
    assert generator.supports_sweep is False
    assert generator.supports_burst is False
    assert generator.supports_harmonic is False
    assert generator.supports_arb is False
    assert generator.supports_arb_upload is False
    assert generator.supports_trigger is False


async def test_optional_method_raises_unsupported_capability() -> None:
    generator = FakeGenerator()

    with pytest.raises(UnsupportedCapabilityError) as info:
        await generator.set_load_high_z(1)

    message = str(info.value)
    assert "FakeGenerator" in message
    assert "set_load_high_z" in message
    assert "output.load.high_z" in message
    assert isinstance(info.value, NotImplementedError)


async def test_required_method_raises_until_implemented() -> None:
    generator = FakeGenerator()

    with pytest.raises(UnsupportedCapabilityError):
        await generator.get_frequency_hz(1)
    with pytest.raises(UnsupportedCapabilityError):
        await generator.identify()


@pytest.mark.parametrize("channel", [0, -1, 3])
async def test_channel_must_be_a_valid_one_based_index(channel: int) -> None:
    with pytest.raises(ValueError):
        await FakeGenerator().get_frequency_hz(channel)


async def test_read_state_validates_only_an_explicit_channel() -> None:
    generator = FakeGenerator()

    with pytest.raises(ValueError):
        await generator.read_state(3)
    with pytest.raises(UnsupportedCapabilityError):
        await generator.read_state(None)


async def test_upload_arb_is_optional() -> None:
    samples: Sequence[float] = [0.0, 0.5, 1.0]

    with pytest.raises(UnsupportedCapabilityError) as info:
        await FakeGenerator().upload_arb(1, "sine", samples)

    assert "arb.upload" in str(info.value)


async def test_context_manager_connects_and_closes() -> None:
    generator = ConnectedGenerator()

    async with generator as entered:
        assert entered is generator
        assert generator.connected is True
        assert generator.closed is False

    assert generator.closed is True


def test_fake_generator_exposes_label_and_display_name() -> None:
    generator = FakeGenerator()

    assert generator.label == "fake"
    assert generator.display_name == "FakeGenerator"
