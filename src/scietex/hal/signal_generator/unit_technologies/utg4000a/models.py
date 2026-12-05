"""Capability profiles for the Uni-T UTG4000A family.

The four models differ only in their frequency ceilings and edge speed; the
feature set, level ranges and modulation matrix are shared. :func:`build_capabilities`
turns a model name into the frozen :class:`SignalGeneratorCapabilities` graph
the driver advertises, and :data:`UTG4162A_CAPABILITIES` is the bench profile.

The amplitude ceiling is frequency-dependent on the real instrument; the
profile advertises the absolute 11.5 Vpp limit and leaves per-band enforcement
to the driver.
"""

from __future__ import annotations

from dataclasses import dataclass

from ...base.capabilities import (
    Access,
    AmplitudeCapabilities,
    AmplitudeUnit,
    ArbCapabilities,
    ArbMode,
    BurstCapabilities,
    BurstType,
    CarrierCapabilities,
    FrequencyLimits,
    HarmonicCapabilities,
    HarmonicType,
    LoadCapabilities,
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

__all__ = [
    "MODEL_LIMITS",
    "ModelLimits",
    "UTG4162A_CAPABILITIES",
    "build_capabilities",
]


@dataclass(frozen=True, slots=True)
class ModelLimits:
    """Per-model frequency ceilings (Hz) and the typical edge time (s)."""

    max_sine_hz: float
    max_square_hz: float
    max_ramp_hz: float
    max_arb_hz: float
    max_harmonic_hz: float
    max_noise_hz: float
    min_rise_fall_s: float


# Datasheet, UTG4000A series: sine / square-pulse / ramp / harmonic / noise /
# arbitrary ceilings and the typical 1 Vpp rise/fall time.
MODEL_LIMITS: dict[str, ModelLimits] = {
    "UTG4082A": ModelLimits(
        max_sine_hz=80e6,
        max_square_hz=30e6,
        max_ramp_hz=2e6,
        max_arb_hz=20e6,
        max_harmonic_hz=40e6,
        max_noise_hz=80e6,
        min_rise_fall_s=7e-9,
    ),
    "UTG4122A": ModelLimits(
        max_sine_hz=120e6,
        max_square_hz=40e6,
        max_ramp_hz=3e6,
        max_arb_hz=30e6,
        max_harmonic_hz=60e6,
        max_noise_hz=120e6,
        min_rise_fall_s=6e-9,
    ),
    "UTG4162A": ModelLimits(
        max_sine_hz=160e6,
        max_square_hz=50e6,
        max_ramp_hz=4e6,
        max_arb_hz=40e6,
        max_harmonic_hz=80e6,
        max_noise_hz=160e6,
        min_rise_fall_s=5e-9,
    ),
    "UTG4202A": ModelLimits(
        max_sine_hz=200e6,
        max_square_hz=60e6,
        max_ramp_hz=5e6,
        max_arb_hz=50e6,
        max_harmonic_hz=100e6,
        max_noise_hz=200e6,
        min_rise_fall_s=5e-9,
    ),
}

_MIN_FREQUENCY_HZ = 1e-6


def build_capabilities(model: str) -> SignalGeneratorCapabilities:
    """Build the capability graph for ``model`` (e.g. ``"UTG4162A"``)."""
    key = model.strip().upper()
    try:
        limits = MODEL_LIMITS[key]
    except KeyError:
        available = ", ".join(sorted(MODEL_LIMITS))
        raise ValueError(
            f"unknown UTG4000A model {model!r}; available models: {available}"
        ) from None

    return SignalGeneratorCapabilities(
        channel_count=2,
        carrier=CarrierCapabilities(
            waveforms=(
                Waveform.SINE,
                Waveform.SQUARE,
                Waveform.RAMP,
                Waveform.PULSE,
                Waveform.NOISE,
                Waveform.DC,
                Waveform.ARB,
                Waveform.HARMONIC,
            ),
            frequency=FrequencyLimits(
                sine_hz=(_MIN_FREQUENCY_HZ, limits.max_sine_hz),
                square_hz=(_MIN_FREQUENCY_HZ, limits.max_square_hz),
                pulse_hz=(_MIN_FREQUENCY_HZ, limits.max_square_hz),
                ramp_hz=(_MIN_FREQUENCY_HZ, limits.max_ramp_hz),
                noise_hz=(_MIN_FREQUENCY_HZ, limits.max_noise_hz),
                arb_hz=(_MIN_FREQUENCY_HZ, limits.max_arb_hz),
                harmonic_hz=(_MIN_FREQUENCY_HZ, limits.max_harmonic_hz),
            ),
            amplitude=AmplitudeCapabilities(
                min_value=1e-3,
                max_value=11.5,
                units=(AmplitudeUnit.VPP, AmplitudeUnit.VRMS, AmplitudeUnit.DBM),
                access=Access(read=True, write=True),
            ),
            offset=OffsetCapabilities(
                min_v=-5.75,
                max_v=5.75,
                access=Access(read=True, write=True),
            ),
            # The receiver accepts -360..360 deg; the base capability contract
            # only carries a non-negative span, so the magnitude is advertised.
            phase_deg=(0.0, 360.0),
            duty_percent=(0.0, 100.0),
            symmetry_percent=(0.0, 100.0),
            high_low=Access(read=True, write=True),
            period=Access(read=True, write=True),
            access=Access(read=True, write=True),
        ),
        output=OutputCapabilities(
            enabled=Access(read=True, write=True),
            sync=Access(read=True, write=True),
            load=LoadCapabilities(
                min_ohm=1.0,
                max_ohm=1000.0,
                high_z=Access(read=False, write=False),
                access=Access(read=True, write=True),
            ),
            invert=Access(read=True, write=True),
        ),
        modulation=ModulationCapabilities(
            types=(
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
            ),
            sources=(ModulationSource.INTERNAL, ModulationSource.EXTERNAL),
            waves=(
                ModulationWave.SINE,
                ModulationWave.SQUARE,
                ModulationWave.RAMP_UP,
                ModulationWave.RAMP_DOWN,
                ModulationWave.NOISE,
                ModulationWave.ARB,
            ),
            frequency_hz=(1e-6, 200e3),
            depth_percent=(0.0, 120.0),
            access=Access(read=True, write=True),
        ),
        sweep=SweepCapabilities(
            types=(SweepType.LINEAR, SweepType.LOGARITHMIC),
            time_s=(1e-3, 500.0),
            access=Access(read=True, write=True),
        ),
        burst=BurstCapabilities(
            types=(BurstType.N_CYCLE, BurstType.INFINITE, BurstType.GATE),
            period_s=(1e-6, 500.0),
            cycles=(1, 50000),
            phase_deg=(0.0, 360.0),
            access=Access(read=True, write=True),
        ),
        harmonic=HarmonicCapabilities(
            types=(
                HarmonicType.ODD,
                HarmonicType.EVEN,
                HarmonicType.ALL,
                HarmonicType.USER,
            ),
            orders=(2, 16),
            access=Access(read=True, write=True),
        ),
        arb=ArbCapabilities(
            modes=(ArbMode.DDS,),
            upload=Access(read=False, write=False),
            access=Access(read=True, write=True),
        ),
        trigger=TriggerCapabilities(
            sources=(
                TriggerSource.INTERNAL,
                TriggerSource.EXTERNAL,
                TriggerSource.MANUAL,
            ),
            access=Access(read=True, write=True),
        ),
    )


UTG4162A_CAPABILITIES = build_capabilities("UTG4162A")
