"""Tests for the frozen capability model."""

from collections.abc import Callable
from dataclasses import FrozenInstanceError

import pytest

from scietex.hal.signal_generator.base.capabilities import (
    Access,
    AmplitudeCapabilities,
    AmplitudeUnit,
    ArbCapabilities,
    ArbMode,
    BurstCapabilities,
    BurstType,
    CarrierCapabilities,
    ChannelMode,
    FrequencyLimits,
    HarmonicCapabilities,
    HarmonicType,
    LoadCapabilities,
    LoadMode,
    ModulationCapabilities,
    ModulationSource,
    ModulationType,
    ModulationWave,
    OffsetCapabilities,
    OutputCapabilities,
    SignalGeneratorCapabilities,
    SweepCapabilities,
    SweepType,
    TriggerCapabilities,
    TriggerSource,
    Waveform,
)

FLAT_FEATURE_FLAGS = (
    "supports_output_sync",
    "supports_invert",
    "supports_load_high_z",
    "supports_sweep",
    "supports_burst",
    "supports_harmonic",
    "supports_arb",
    "supports_trigger",
)


def test_access_is_truthy_when_readable_or_writable() -> None:
    assert not Access()
    assert Access(read=True)
    assert Access(write=True)
    assert Access(read=True, write=True)


def test_default_capabilities_support_nothing() -> None:
    capabilities = SignalGeneratorCapabilities()

    assert capabilities.channel_count == 0
    assert capabilities.waveforms == ()
    assert capabilities.modulation_types == ()
    assert capabilities.amplitude_units == ()
    assert capabilities.carrier.frequency == FrequencyLimits()
    assert capabilities.output.load == LoadCapabilities()


@pytest.mark.parametrize("flag", FLAT_FEATURE_FLAGS)
def test_flat_feature_flags_default_to_unsupported(flag: str) -> None:
    assert getattr(SignalGeneratorCapabilities(), flag) is False


def test_capabilities_are_immutable() -> None:
    capabilities = SignalGeneratorCapabilities(channel_count=2)

    with pytest.raises(FrozenInstanceError):
        capabilities.channel_count = 1  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        capabilities.carrier.phase_deg = (0.0, 180.0)  # type: ignore[misc]


def test_capabilities_use_slots() -> None:
    assert not hasattr(SignalGeneratorCapabilities(), "__dict__")
    assert not hasattr(Access(), "__dict__")


def test_negative_channel_count_is_rejected() -> None:
    with pytest.raises(ValueError):
        SignalGeneratorCapabilities(channel_count=-1)


@pytest.mark.parametrize(
    "factory",
    [
        lambda: FrequencyLimits(sine_hz=(10.0, 1.0)),
        lambda: AmplitudeCapabilities(min_value=2.0, max_value=1.0),
        lambda: OffsetCapabilities(min_v=1.0, max_v=-1.0),
        lambda: CarrierCapabilities(phase_deg=(10.0, 1.0)),
        lambda: CarrierCapabilities(duty_percent=(10.0, 1.0)),
        lambda: CarrierCapabilities(symmetry_percent=(10.0, 1.0)),
        lambda: LoadCapabilities(min_ohm=100.0, max_ohm=50.0),
        lambda: ModulationCapabilities(frequency_hz=(10.0, 1.0)),
        lambda: ModulationCapabilities(depth_percent=(10.0, 1.0)),
        lambda: SweepCapabilities(time_s=(10.0, 1.0)),
        lambda: BurstCapabilities(period_s=(10.0, 1.0)),
        lambda: BurstCapabilities(cycles=(10, 1)),
        lambda: BurstCapabilities(phase_deg=(10.0, 1.0)),
        lambda: HarmonicCapabilities(orders=(10, 1)),
    ],
)
def test_unordered_bounds_are_rejected(factory: Callable[[], object]) -> None:
    with pytest.raises(ValueError):
        factory()


@pytest.mark.parametrize(
    "factory",
    [
        lambda: FrequencyLimits(sine_hz=(-1.0, 1.0)),
        lambda: AmplitudeCapabilities(min_value=-1.0),
        lambda: CarrierCapabilities(phase_deg=(-1.0, 1.0)),
        lambda: LoadCapabilities(min_ohm=-1.0),
        lambda: SweepCapabilities(time_s=(-1.0, 1.0)),
        lambda: HarmonicCapabilities(orders=(-1, 1)),
    ],
)
def test_negative_bounds_are_rejected(factory: Callable[[], object]) -> None:
    with pytest.raises(ValueError):
        factory()


def test_flat_flags_derive_from_nested_groups() -> None:
    capabilities = SignalGeneratorCapabilities(
        channel_count=2,
        output=OutputCapabilities(
            sync=Access(read=True),
            invert=Access(write=True),
            load=LoadCapabilities(high_z=Access(read=True)),
        ),
        sweep=SweepCapabilities(access=Access(read=True)),
        burst=BurstCapabilities(access=Access(write=True)),
        harmonic=HarmonicCapabilities(access=Access(read=True)),
        arb=ArbCapabilities(access=Access(read=True)),
        trigger=TriggerCapabilities(access=Access(write=True)),
    )

    assert capabilities.supports_output_sync is True
    assert capabilities.supports_invert is True
    assert capabilities.supports_load_high_z is True
    assert capabilities.supports_sweep is True
    assert capabilities.supports_burst is True
    assert capabilities.supports_harmonic is True
    assert capabilities.supports_arb is True
    assert capabilities.supports_trigger is True


def test_flat_views_expose_supported_values() -> None:
    capabilities = SignalGeneratorCapabilities(
        carrier=CarrierCapabilities(
            waveforms=(Waveform.SINE, Waveform.SQUARE),
            amplitude=AmplitudeCapabilities(units=(AmplitudeUnit.VPP,)),
        ),
        modulation=ModulationCapabilities(types=(ModulationType.AM,)),
    )

    assert capabilities.waveforms == (Waveform.SINE, Waveform.SQUARE)
    assert capabilities.modulation_types == (ModulationType.AM,)
    assert capabilities.amplitude_units == (AmplitudeUnit.VPP,)


def test_enum_values_are_stable_wire_tokens() -> None:
    assert Waveform.SINE == "sine"
    assert AmplitudeUnit.DBM == "dbm"
    assert ChannelMode.CONTINUOUS == "continuous"
    assert ModulationType.QPSK == "qpsk"
    assert ModulationSource.EXTERNAL == "external"
    assert ModulationWave.RAMP_DOWN == "ramp_down"
    assert SweepType.LOGARITHMIC == "logarithmic"
    assert BurstType.N_CYCLE == "n_cycle"
    assert HarmonicType.USER == "user"
    assert ArbMode.DDS == "dds"
    assert TriggerSource.MANUAL == "manual"
    assert LoadMode.HIGH_Z == "high_z"
