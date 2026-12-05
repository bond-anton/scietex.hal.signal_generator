"""Tests for the UTG4000A capability profiles."""

from __future__ import annotations

from dataclasses import replace

import pytest

from scietex.hal.signal_generator.base.capabilities import (
    Access,
    AmplitudeUnit,
    ArbMode,
    BurstType,
    HarmonicType,
    LoadMode,
    ModulationSource,
    ModulationType,
    ModulationWave,
    SweepType,
    TriggerSource,
    Waveform,
)
from scietex.hal.signal_generator.unit_technologies.utg4000a.models import (
    MODEL_LIMITS,
    UTG4162A_CAPABILITIES,
    ModelLimits,
    build_capabilities,
)

EXPECTED_LIMITS = {
    "UTG4082A": (80e6, 30e6, 2e6, 20e6, 40e6, 80e6, 7e-9),
    "UTG4122A": (120e6, 40e6, 3e6, 30e6, 60e6, 120e6, 6e-9),
    "UTG4162A": (160e6, 50e6, 4e6, 40e6, 80e6, 160e6, 5e-9),
    "UTG4202A": (200e6, 60e6, 5e6, 50e6, 100e6, 200e6, 5e-9),
}


def test_model_limits_cover_the_family() -> None:
    assert set(MODEL_LIMITS) == set(EXPECTED_LIMITS)
    for model, expected in EXPECTED_LIMITS.items():
        limits = MODEL_LIMITS[model]
        assert isinstance(limits, ModelLimits)
        assert (
            limits.max_sine_hz,
            limits.max_square_hz,
            limits.max_ramp_hz,
            limits.max_arb_hz,
            limits.max_harmonic_hz,
            limits.max_noise_hz,
            limits.min_rise_fall_s,
        ) == expected


def test_utg4162a_top_level() -> None:
    caps = UTG4162A_CAPABILITIES
    assert caps.channel_count == 2
    assert caps.waveforms == (
        Waveform.SINE,
        Waveform.SQUARE,
        Waveform.RAMP,
        Waveform.PULSE,
        Waveform.NOISE,
        Waveform.DC,
        Waveform.ARB,
        Waveform.HARMONIC,
    )


def test_utg4162a_frequency_limits() -> None:
    frequency = UTG4162A_CAPABILITIES.carrier.frequency
    assert frequency.sine_hz == (1e-6, 160e6)
    assert frequency.square_hz == (1e-6, 50e6)
    assert frequency.pulse_hz == (1e-6, 50e6)
    assert frequency.ramp_hz == (1e-6, 4e6)
    assert frequency.noise_hz == (1e-6, 160e6)
    assert frequency.arb_hz == (1e-6, 40e6)
    assert frequency.harmonic_hz == (1e-6, 80e6)


def test_utg4162a_level_and_shape() -> None:
    carrier = UTG4162A_CAPABILITIES.carrier
    assert carrier.amplitude.min_value == 1e-3
    assert carrier.amplitude.max_value == 11.5
    assert carrier.amplitude.units == (
        AmplitudeUnit.VPP,
        AmplitudeUnit.VRMS,
        AmplitudeUnit.DBM,
    )
    assert carrier.amplitude.access == Access(read=True, write=True)
    assert carrier.offset.min_v == -5.75
    assert carrier.offset.max_v == 5.75
    assert carrier.offset.access == Access(read=True, write=True)
    assert carrier.phase_deg == (0.0, 360.0)
    assert carrier.duty_percent == (0.0, 100.0)
    assert carrier.symmetry_percent == (0.0, 100.0)
    assert carrier.high_low == Access(read=True, write=True)
    assert carrier.period == Access(read=True, write=True)
    assert carrier.access == Access(read=True, write=True)


def test_utg4162a_output() -> None:
    output = UTG4162A_CAPABILITIES.output
    assert output.enabled == Access(read=True, write=True)
    assert output.sync == Access(read=True, write=True)
    assert output.invert == Access(read=True, write=True)
    assert output.load.min_ohm == 1.0
    assert output.load.max_ohm == 1000.0
    assert output.load.high_z == Access(read=False, write=False)
    assert output.load.access == Access(read=True, write=True)
    assert output.load.high_z.read is False
    assert LoadMode.OHMS.value == "ohms"


def test_utg4162a_modulation() -> None:
    modulation = UTG4162A_CAPABILITIES.modulation
    assert modulation.types == (
        ModulationType.AM,
        ModulationType.FM,
        ModulationType.PM,
        ModulationType.ASK,
        ModulationType.FSK,
        ModulationType.PSK,
        ModulationType.BPSK,
        ModulationType.QPSK,
        ModulationType.OSK,
        ModulationType.QAM,
        ModulationType.PWM,
        ModulationType.SUM,
    )
    assert modulation.sources == (
        ModulationSource.INTERNAL,
        ModulationSource.EXTERNAL,
    )
    assert modulation.waves == (
        ModulationWave.SINE,
        ModulationWave.SQUARE,
        ModulationWave.RAMP_UP,
        ModulationWave.RAMP_DOWN,
        ModulationWave.NOISE,
        ModulationWave.ARB,
    )
    assert modulation.frequency_hz == (1e-6, 200e3)
    assert modulation.depth_percent == (0.0, 120.0)
    assert modulation.access == Access(read=True, write=True)


def test_utg4162a_sweep_burst_harmonic_arb_trigger() -> None:
    caps = UTG4162A_CAPABILITIES
    assert caps.sweep.types == (SweepType.LINEAR, SweepType.LOGARITHMIC)
    assert caps.sweep.time_s == (1e-3, 500.0)
    assert caps.sweep.access == Access(read=True, write=True)

    assert caps.burst.types == (
        BurstType.N_CYCLE,
        BurstType.INFINITE,
        BurstType.GATE,
    )
    assert caps.burst.period_s == (1e-6, 500.0)
    assert caps.burst.cycles == (1, 50000)
    assert caps.burst.phase_deg == (0.0, 360.0)
    assert caps.burst.access == Access(read=True, write=True)

    assert caps.harmonic.types == (
        HarmonicType.ODD,
        HarmonicType.EVEN,
        HarmonicType.ALL,
        HarmonicType.USER,
    )
    assert caps.harmonic.orders == (2, 16)
    assert caps.harmonic.access == Access(read=True, write=True)

    assert caps.arb.modes == (ArbMode.DDS,)
    assert caps.arb.upload == Access(read=False, write=False)
    assert caps.arb.access == Access(read=True, write=True)

    assert caps.trigger.sources == (
        TriggerSource.INTERNAL,
        TriggerSource.EXTERNAL,
        TriggerSource.MANUAL,
    )
    assert caps.trigger.access == Access(read=True, write=True)


def test_utg4162a_feature_flags() -> None:
    caps = UTG4162A_CAPABILITIES
    assert caps.supports_output_sync is True
    assert caps.supports_invert is True
    assert caps.supports_load_high_z is False
    assert caps.supports_sweep is True
    assert caps.supports_burst is True
    assert caps.supports_harmonic is True
    assert caps.supports_arb is True
    assert caps.supports_trigger is True
    assert caps.arb.upload.write is False


def test_build_is_case_insensitive() -> None:
    assert build_capabilities("utg4162a") == UTG4162A_CAPABILITIES
    assert build_capabilities(" UTG4162A ") == UTG4162A_CAPABILITIES


def test_build_rejects_unknown_model() -> None:
    with pytest.raises(ValueError):
        build_capabilities("UTG9999X")


def test_other_models_differ_only_in_limits() -> None:
    reference = UTG4162A_CAPABILITIES
    for model in ("UTG4082A", "UTG4122A", "UTG4202A"):
        built = build_capabilities(model)
        assert built.carrier.frequency != reference.carrier.frequency
        rebuilt = replace(
            reference,
            carrier=replace(reference.carrier, frequency=built.carrier.frequency),
        )
        assert rebuilt == built
