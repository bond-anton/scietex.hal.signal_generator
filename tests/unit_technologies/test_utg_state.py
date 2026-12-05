"""Round-trip state tests: configure through setters, read the snapshot back."""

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
from scietex.hal.signal_generator.unit_technologies.utg4000a import UTG4162A
from tests.unit_technologies.fake_generator import FakeGeneratorTransport


async def test_configured_values_appear_in_the_snapshot() -> None:
    async with UTG4162A(transport=FakeGeneratorTransport()) as gen:
        await gen.set_waveform(1, Waveform.SINE)
        await gen.set_frequency_hz(1, 2.5e6)
        await gen.set_amplitude(1, 2.0)
        await gen.set_amplitude_unit(1, AmplitudeUnit.VRMS)
        await gen.set_offset_v(1, 0.5)
        await gen.set_phase_deg(1, 45.0)
        await gen.set_high_level_v(1, 1.5)
        await gen.set_low_level_v(1, -1.5)
        await gen.set_duty_percent(1, 30.0)
        await gen.set_symmetry_percent(1, 40.0)
        await gen.set_output_enabled(1, True)
        await gen.set_load_ohm(1, 50.0)
        await gen.set_inverted(1, True)
        await gen.set_modulation_type(1, ModulationType.FM)
        await gen.set_modulation_source(1, ModulationSource.EXTERNAL)
        await gen.set_modulation_wave(1, ModulationWave.RAMP_UP)
        await gen.set_modulation_frequency_hz(1, 2e3)
        await gen.set_modulation_depth_percent(1, 25.0)
        await gen.set_fsk_frequency_hz(1, 5e5)
        await gen.set_psk_phase_deg(1, 30.0)
        await gen.set_pwm_duty_percent(1, 60.0)
        await gen.set_sweep_type(1, SweepType.LOGARITHMIC)
        await gen.set_sweep_time_s(1, 2.0)
        await gen.set_sweep_start_hz(1, 1e3)
        await gen.set_sweep_stop_hz(1, 1e5)
        await gen.set_burst_type(1, BurstType.GATE)
        await gen.set_burst_period_s(1, 0.02)
        await gen.set_burst_phase_deg(1, 90.0)
        await gen.set_burst_cycles(1, 7)
        await gen.set_harmonic_type(1, HarmonicType.EVEN)
        await gen.set_harmonic_order(1, 4)
        await gen.set_arb_mode(1, ArbMode.DDS)
        await gen.set_trigger_source(1, TriggerSource.MANUAL)

        state = await gen.read_state(1)

    channel = state.channels[0]
    assert channel.carrier.waveform is Waveform.SINE
    assert channel.carrier.frequency_hz == 2.5e6
    assert channel.carrier.period_s == pytest.approx(1.0 / 2.5e6)
    assert channel.carrier.amplitude == pytest.approx(2.0)
    assert channel.carrier.amplitude_unit is AmplitudeUnit.VRMS
    assert channel.carrier.offset_v == pytest.approx(0.5)
    assert channel.carrier.phase_deg == pytest.approx(45.0)
    assert channel.carrier.high_level_v == pytest.approx(1.5)
    assert channel.carrier.low_level_v == pytest.approx(-1.5)
    assert channel.carrier.duty_percent == pytest.approx(30.0)
    assert channel.carrier.symmetry_percent == pytest.approx(40.0)

    assert channel.output.enabled is True
    assert channel.output.sync_enabled is True
    assert channel.output.load == OutputLoad(mode=LoadMode.OHMS, ohms=50.0)
    assert channel.output.inverted is True

    assert channel.modulation.type is ModulationType.FM
    assert channel.modulation.source is ModulationSource.EXTERNAL
    assert channel.modulation.wave is ModulationWave.RAMP_UP
    assert channel.modulation.frequency_hz == pytest.approx(2e3)
    assert channel.modulation.depth_percent == pytest.approx(25.0)
    assert channel.modulation.fsk_frequency_hz == pytest.approx(5e5)
    assert channel.modulation.psk_phase_deg == pytest.approx(30.0)
    assert channel.modulation.pwm_duty_percent == pytest.approx(60.0)

    assert channel.sweep.type is SweepType.LOGARITHMIC
    assert channel.sweep.time_s == pytest.approx(2.0)
    assert channel.sweep.start_hz == pytest.approx(1e3)
    assert channel.sweep.stop_hz == pytest.approx(1e5)

    assert channel.burst.type is BurstType.GATE
    assert channel.burst.period_s == pytest.approx(0.02)
    assert channel.burst.phase_deg == pytest.approx(90.0)
    assert channel.burst.cycles == 7

    assert channel.harmonic.type is HarmonicType.EVEN
    assert channel.harmonic.order == 4
    assert channel.arb_mode is ArbMode.DDS
    assert channel.trigger_source is TriggerSource.MANUAL


async def test_defaults_match_the_emulated_bench_unit() -> None:
    async with UTG4162A(transport=FakeGeneratorTransport()) as gen:
        first_state = await gen.read_state(1)
        second_state = await gen.read_state(2)

    first = first_state.channels[0]
    second = second_state.channels[0]

    assert first.carrier.waveform is Waveform.SQUARE
    assert first.carrier.frequency_hz == 1e4
    assert first.carrier.period_s == pytest.approx(1e-4)
    assert first.carrier.amplitude == pytest.approx(0.1)
    assert first.carrier.amplitude_unit is AmplitudeUnit.VPP
    assert first.carrier.offset_v == pytest.approx(0.0)
    assert first.carrier.phase_deg == pytest.approx(0.0)
    assert first.carrier.high_level_v == pytest.approx(0.05)
    assert first.carrier.low_level_v == pytest.approx(-0.05)
    assert first.carrier.duty_percent == pytest.approx(50.0)
    assert first.carrier.symmetry_percent == pytest.approx(50.0)
    assert first.carrier.arb_name == "AbsSine.bsv"

    assert first.output.enabled is False
    assert first.output.sync_enabled is True
    assert first.output.load == OutputLoad(mode=LoadMode.OHMS, ohms=1000.0)
    assert first.output.inverted is False

    assert first.mode is ChannelMode.MODULATION
    assert first.modulation.type is ModulationType.AM
    assert first.modulation.source is ModulationSource.INTERNAL
    assert first.modulation.wave is ModulationWave.SINE
    assert first.modulation.frequency_hz == pytest.approx(1e4)
    assert first.modulation.depth_percent == pytest.approx(100.0)
    assert first.modulation.arb_name == "AbsSine.bsv"
    assert first.modulation.fsk_frequency_hz == pytest.approx(1e6)
    assert first.modulation.psk_phase_deg == pytest.approx(90.0)
    assert first.modulation.pwm_duty_percent == pytest.approx(50.0)

    assert first.sweep.type is SweepType.LINEAR
    assert first.sweep.time_s == pytest.approx(1e-3)
    assert first.sweep.start_hz == pytest.approx(1e4)
    assert first.sweep.stop_hz == pytest.approx(1e6)

    assert first.burst.type is BurstType.N_CYCLE
    assert first.burst.period_s == pytest.approx(1e-3)
    assert first.burst.phase_deg == pytest.approx(0.0)
    assert first.burst.cycles == 2

    assert first.harmonic.type is HarmonicType.ODD
    assert first.harmonic.order == 2
    assert first.arb_mode is ArbMode.DDS
    assert first.trigger_source is TriggerSource.INTERNAL

    assert second.mode is ChannelMode.CONTINUOUS
    assert second.carrier.waveform is Waveform.SINE
    assert second.carrier.frequency_hz == 1e6
    assert second.carrier.amplitude == pytest.approx(1.0)


async def test_no_channel_returns_both_channels() -> None:
    async with UTG4162A(transport=FakeGeneratorTransport()) as gen:
        state = await gen.read_state()

    assert tuple(channel.channel for channel in state.channels) == (1, 2)
    assert [channel.carrier.frequency_hz for channel in state.channels] == [1e4, 1e6]
