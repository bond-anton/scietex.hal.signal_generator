"""Tests for the immutable state snapshots."""

import msgspec
import pytest

from scietex.hal.signal_generator.base.capabilities import (
    AmplitudeUnit,
    ArbMode,
    BurstType,
    ChannelMode,
    HarmonicType,
    LoadMode,
    ModulationSource,
    ModulationType,
    ModulationWave,
    SweepType,
    TriggerSource,
    Waveform,
)
from scietex.hal.signal_generator.base.data import (
    BurstState,
    CarrierState,
    ChannelState,
    DeviceIdentity,
    GeneratorState,
    HarmonicState,
    ModulationState,
    OutputLoad,
    OutputState,
    SignalGeneratorState,
    SweepState,
    SystemInfo,
    SystemState,
)


def _field_names(struct: type[msgspec.Struct]) -> tuple[str, ...]:
    return tuple(field.name for field in msgspec.structs.fields(struct))


def test_channel_state_defaults_are_all_unreported() -> None:
    state = ChannelState(channel=1)

    assert state.channel == 1
    assert state.mode is None
    assert state.arb_mode is None
    assert state.trigger_source is None
    assert state.carrier == CarrierState()
    assert state.output == OutputState()
    assert state.modulation == ModulationState()
    assert state.sweep == SweepState()
    assert state.burst == BurstState()
    assert state.harmonic == HarmonicState()


def test_generator_state_defaults_are_all_unreported() -> None:
    state = GeneratorState()

    assert state.identity is None
    assert state.system is None
    assert state.channels == ()


def test_signal_generator_state_is_the_generator_state() -> None:
    assert SignalGeneratorState is GeneratorState
    assert isinstance(SignalGeneratorState(), GeneratorState)


def test_none_stays_none_through_construction() -> None:
    state = ChannelState(
        channel=2,
        mode=None,
        carrier=CarrierState(frequency_hz=None, amplitude=None, waveform=None),
        output=OutputState(enabled=None, load=None),
        sweep=SweepState(start_hz=None, stop_hz=None),
    )

    assert state.mode is None
    assert state.carrier.frequency_hz is None
    assert state.carrier.amplitude is None
    assert state.carrier.waveform is None
    assert state.output.enabled is None
    assert state.output.load is None
    assert state.sweep.start_hz is None
    assert state.sweep.stop_hz is None


def test_reported_values_round_trip_through_a_snapshot() -> None:
    state = GeneratorState(
        identity=DeviceIdentity(
            vendor="UNI-T Technologies",
            model="UTG4162A",
            serial="AWG4324360006",
            firmware="V2.00.0013",
            raw="UNI-T Technologies,UTG4162A,AWG4324360006,V2.00.0013",
        ),
        channels=(
            ChannelState(
                channel=1,
                mode=ChannelMode.CONTINUOUS,
                carrier=CarrierState(
                    waveform=Waveform.SINE,
                    frequency_hz=1000.0,
                    period_s=0.001,
                    amplitude=1.0,
                    amplitude_unit=AmplitudeUnit.VPP,
                    offset_v=0.0,
                    phase_deg=0.0,
                    duty_percent=50.0,
                    symmetry_percent=50.0,
                ),
                output=OutputState(
                    enabled=True,
                    load=OutputLoad(mode=LoadMode.OHMS, ohms=50.0),
                    inverted=False,
                ),
                modulation=ModulationState(
                    type=ModulationType.AM,
                    source=ModulationSource.INTERNAL,
                    wave=ModulationWave.SINE,
                    frequency_hz=1000.0,
                    depth_percent=50.0,
                ),
                sweep=SweepState(
                    type=SweepType.LINEAR,
                    time_s=1.0,
                    start_hz=100.0,
                    stop_hz=2000.0,
                ),
                burst=BurstState(
                    type=BurstType.N_CYCLE, period_s=0.1, phase_deg=0.0, cycles=3
                ),
                harmonic=HarmonicState(type=HarmonicType.ODD, order=3),
                arb_mode=ArbMode.DDS,
                trigger_source=TriggerSource.INTERNAL,
            ),
        ),
    )

    channel = state.channels[0]
    assert channel.carrier.frequency_hz == 1000.0
    assert channel.carrier.period_s == 0.001
    assert channel.carrier.waveform is Waveform.SINE
    assert channel.output.enabled is True
    assert channel.output.load == OutputLoad(mode=LoadMode.OHMS, ohms=50.0)
    assert channel.modulation.type is ModulationType.AM
    assert channel.sweep.type is SweepType.LINEAR
    assert channel.burst.cycles == 3
    assert channel.harmonic.order == 3
    assert channel.arb_mode is ArbMode.DDS
    assert channel.trigger_source is TriggerSource.INTERNAL
    assert state.identity is not None
    assert state.identity.model == "UTG4162A"


def test_partial_channel_snapshot_leaves_the_rest_unreported() -> None:
    state = ChannelState(channel=2, carrier=CarrierState(frequency_hz=250.0))

    assert state.carrier.frequency_hz == 250.0
    assert state.carrier.amplitude is None
    assert state.output.enabled is None
    assert state.modulation.type is None
    assert state.burst.cycles is None


def test_identity_exposes_vendor_as_manufacturer() -> None:
    identity = DeviceIdentity(vendor="UNI-T Technologies")

    assert identity.manufacturer == "UNI-T Technologies"
    assert identity.model is None
    assert identity.raw == ""


def test_system_info_keeps_reported_strings_verbatim() -> None:
    info = SystemInfo(
        build_date="20220225",
        firmware="V2.00.0013",
        hardware="V2.00",
        device_type="AWG",
        family="UTG4000",
        max_frequency="160MHz",
        raw="20220225,V2.00.0013,V2.00,AWG,UTG4000,160MHz,",
    )
    system = SystemState(language="EN", beep_enabled=False, keys_locked=True, info=info)

    assert system.info is not None
    assert system.info.max_frequency == "160MHz"
    assert system.beep_enabled is False
    assert system.keys_locked is True


def test_snapshots_are_immutable() -> None:
    state = GeneratorState()
    channel = ChannelState(channel=1)
    identity = DeviceIdentity(vendor="UNI-T")

    with pytest.raises(AttributeError):
        state.identity = DeviceIdentity()  # type: ignore[misc]
    with pytest.raises(AttributeError):
        channel.channel = 2  # type: ignore[misc]
    with pytest.raises(AttributeError):
        identity.vendor = "other"  # type: ignore[misc]


def test_channel_state_field_order() -> None:
    assert _field_names(ChannelState) == (
        "channel",
        "mode",
        "carrier",
        "output",
        "modulation",
        "sweep",
        "burst",
        "harmonic",
        "arb_mode",
        "trigger_source",
    )


def test_carrier_state_field_order() -> None:
    assert _field_names(CarrierState) == (
        "waveform",
        "frequency_hz",
        "period_s",
        "amplitude",
        "amplitude_unit",
        "offset_v",
        "phase_deg",
        "high_level_v",
        "low_level_v",
        "duty_percent",
        "symmetry_percent",
        "arb_name",
    )


def test_identity_field_order() -> None:
    assert _field_names(DeviceIdentity) == (
        "vendor",
        "model",
        "serial",
        "firmware",
        "raw",
    )


def test_structs_encode_without_losing_unreported_fields() -> None:
    encoded = msgspec.to_builtins(ChannelState(channel=1))

    assert encoded["channel"] == 1
    assert encoded["carrier"]["frequency_hz"] is None
    assert encoded["output"]["enabled"] is None
