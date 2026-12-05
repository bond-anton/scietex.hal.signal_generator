"""Read-side behaviour of the UTG4162A driver against the stateful fake."""

from __future__ import annotations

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
from scietex.hal.signal_generator.base.data import OutputLoad
from scietex.hal.signal_generator.base.protocol import SignalGeneratorProtocol
from scietex.hal.signal_generator.unit_technologies.utg4000a import UTG4162A
from tests.unit_technologies.fake_generator import FakeGeneratorTransport

GETTERS = [
    ("get_waveform", (1,), ":CHANnel1:BASE:WAVE?"),
    ("get_frequency_hz", (1,), ":CHANnel1:BASE:FREQuency?"),
    ("get_period_s", (1,), ":CHANnel1:BASE:PERiod?"),
    ("get_amplitude", (1,), ":CHANnel1:BASE:AMPLitude?"),
    ("get_amplitude_unit", (1,), ":CHANnel1:AMPLitude:UNIT?"),
    ("get_offset_v", (1,), ":CHANnel1:BASE:OFFSet?"),
    ("get_phase_deg", (1,), ":CHANnel1:BASE:PHASe?"),
    ("get_high_level_v", (1,), ":CHANnel1:BASE:HIGH?"),
    ("get_low_level_v", (1,), ":CHANnel1:BASE:LOW?"),
    ("get_duty_percent", (1,), ":CHANnel1:BASE:DUTY?"),
    ("get_symmetry_percent", (1,), ":CHANnel1:RAMP:SYMMetry?"),
    ("get_output_enabled", (1,), ":CHANnel1:OUTPut?"),
    ("get_output_sync", (), ":CHANnel1:OUTPut:SYNC?"),
    ("get_load", (1,), ":CHANnel1:LOAD?"),
    ("get_inverted", (1,), ":CHANnel1:INV?"),
    ("get_channel_mode", (1,), ":CHANnel1:MODE?"),
    ("get_modulation_type", (1,), ":CHANnel1:MOD:TYPE?"),
    ("get_modulation_source", (1,), ":CHANnel1:MOD:SOURce?"),
    ("get_modulation_wave", (1,), ":CHANnel1:MOD:WAVE?"),
    ("get_modulation_frequency_hz", (1,), ":CHANnel1:MOD:FREQuency?"),
    ("get_modulation_depth_percent", (1,), ":CHANnel1:MOD:DEPTh?"),
    ("get_modulation_arb_name", (1,), ":CHANnel1:MOD:ARB?"),
    ("get_fsk_frequency_hz", (1,), ":CHANnel1:FSK:FREQuency?"),
    ("get_psk_phase_deg", (1,), ":CHANnel1:PSK:PHASe?"),
    ("get_pwm_duty_percent", (1,), ":CHANnel1:PWM:DUTY?"),
    ("get_sweep_type", (1,), ":CHANnel1:SWEep:TYPE?"),
    ("get_sweep_time_s", (1,), ":CHANnel1:SWEep:TIME?"),
    ("get_sweep_start_hz", (1,), ":CHANnel1:SWEep:FREQuency:STARt?"),
    ("get_sweep_stop_hz", (1,), ":CHANnel1:SWEep:FREQuency:STOP?"),
    ("get_burst_type", (1,), ":CHANnel1:BURSt:TYPE?"),
    ("get_burst_period_s", (1,), ":CHANnel1:BURSt:PERiod?"),
    ("get_burst_phase_deg", (1,), ":CHANnel1:BURSt:PHASe?"),
    ("get_burst_cycles", (1,), ":CHANnel1:BURSt:CYCles?"),
    ("get_harmonic_type", (1,), ":CHANnel1:HARMonic:TYPE?"),
    ("get_harmonic_order", (1,), ":CHANnel1:HARMonic:ORDER?"),
    ("get_arb_mode", (1,), ":CHANnel1:ARB:MODE?"),
    ("get_trigger_source", (1,), ":CHANnel1:TRIGger:SOURce?"),
]


def test_the_driver_satisfies_the_protocol() -> None:
    assert isinstance(
        UTG4162A(transport=FakeGeneratorTransport()), SignalGeneratorProtocol
    )


async def test_identify_parses_every_idn_field() -> None:
    async with UTG4162A(transport=FakeGeneratorTransport()) as gen:
        identity = await gen.identify()

    assert identity.vendor == "UNI-T Technologies"
    assert identity.model == "UTG4162A"
    assert identity.serial == "AWG4324360006"
    assert identity.firmware == "V2.00.0013"
    assert identity.manufacturer == "UNI-T Technologies"
    assert identity.raw == ("UNI-T Technologies,UTG4162A,AWG4324360006,V2.00.0013")


async def test_system_info_parses_the_comma_separated_fields() -> None:
    async with UTG4162A(transport=FakeGeneratorTransport()) as gen:
        info = await gen.read_system_info()

    assert info.build_date == "20220225"
    assert info.firmware == "V2.00.0013"
    assert info.hardware == "V2.00"
    assert info.device_type == "AWG"
    assert info.family == "UTG4000"
    assert info.max_frequency == "160MHz"
    assert info.reserved == "500.0MSa/s,2CH,UTG4162A,**,AWG4324360006,*,*"
    assert info.raw == (
        "20220225,V2.00.0013,V2.00,AWG,UTG4000,160MHz,500.0MSa/s,2CH,"
        "UTG4162A,**,AWG4324360006,*,*"
    )


@pytest.mark.parametrize(("method", "args", "query"), GETTERS)
async def test_each_getter_issues_its_documented_query(
    method: str, args: tuple[object, ...], query: str
) -> None:
    fake = FakeGeneratorTransport()
    async with UTG4162A(transport=fake) as gen:
        await getattr(gen, method)(*args)

    assert fake.commands == [query]


async def test_numeric_and_enum_getters_parse_the_reported_casing() -> None:
    async with UTG4162A(transport=FakeGeneratorTransport()) as gen:
        assert await gen.get_frequency_hz(1) == 1e4
        assert await gen.get_amplitude(1) == pytest.approx(0.1)
        assert await gen.get_load(1) == OutputLoad(mode=LoadMode.OHMS, ohms=1000.0)
        assert await gen.get_waveform(1) is Waveform.SQUARE
        assert await gen.get_amplitude_unit(1) is AmplitudeUnit.VPP
        assert await gen.get_channel_mode(1) is ChannelMode.MODULATION
        assert await gen.get_modulation_type(1) is ModulationType.AM
        assert await gen.get_modulation_source(1) is ModulationSource.INTERNAL
        assert await gen.get_modulation_wave(1) is ModulationWave.SINE
        assert await gen.get_sweep_type(1) is SweepType.LINEAR
        assert await gen.get_burst_type(1) is BurstType.N_CYCLE
        assert await gen.get_harmonic_type(1) is HarmonicType.ODD
        assert await gen.get_arb_mode(1) is ArbMode.DDS
        assert await gen.get_trigger_source(1) is TriggerSource.INTERNAL


async def test_arb_names_drop_the_internal_wrapper_and_quotes() -> None:
    async with UTG4162A(transport=FakeGeneratorTransport()) as gen:
        assert await gen.get_modulation_arb_name(1) == "AbsSine.bsv"


async def test_read_state_assembles_identity_system_and_both_channels() -> None:
    async with UTG4162A(transport=FakeGeneratorTransport()) as gen:
        state = await gen.read_state()

    assert state.identity is not None
    assert state.identity.model == "UTG4162A"
    assert state.system is not None
    assert state.system.language == "ENGLish"
    assert state.system.beep_enabled is True
    assert state.system.keys_locked is False
    assert state.system.info is not None
    assert state.system.info.family == "UTG4000"

    assert tuple(channel.channel for channel in state.channels) == (1, 2)
    first, second = state.channels
    assert first.carrier.frequency_hz == 1e4
    assert first.carrier.waveform is Waveform.SQUARE
    assert first.mode is ChannelMode.MODULATION
    assert second.carrier.frequency_hz == 1e6
    assert second.carrier.waveform is Waveform.SINE
    assert second.mode is ChannelMode.CONTINUOUS


async def test_read_state_for_one_channel_returns_only_that_channel() -> None:
    async with UTG4162A(transport=FakeGeneratorTransport()) as gen:
        state = await gen.read_state(2)

    assert len(state.channels) == 1
    channel = state.channels[0]
    assert channel.channel == 2
    assert channel.carrier.amplitude == pytest.approx(1.0)
    assert channel.output.enabled is False
    assert channel.output.sync_enabled is True


async def test_unparseable_field_becomes_none_instead_of_failing_the_snapshot() -> None:
    fake = FakeGeneratorTransport()
    fake.set_value("CHANNEL1:BASE:AMPLITUDE", "")
    async with UTG4162A(transport=fake) as gen:
        state = await gen.read_state(1)

    channel = state.channels[0]
    assert channel.carrier.amplitude is None
    assert channel.carrier.frequency_hz == 1e4


@pytest.mark.parametrize("channel", [0, 3, -1])
async def test_out_of_range_channels_are_rejected(channel: int) -> None:
    async with UTG4162A(transport=FakeGeneratorTransport()) as gen:
        with pytest.raises(ValueError):
            await gen.read_state(channel)
        with pytest.raises(ValueError):
            await gen.get_frequency_hz(channel)


async def test_a_bool_channel_is_rejected() -> None:
    async with UTG4162A(transport=FakeGeneratorTransport()) as gen:
        with pytest.raises(ValueError):
            await gen.get_frequency_hz(True)
