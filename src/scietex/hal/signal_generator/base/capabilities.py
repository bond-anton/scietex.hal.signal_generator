"""Frozen capability model shared by every signal generator driver.

Every group defaults to "unsupported": a driver declares only the feature groups
it actually implements, and a zeroed range or a falsy :class:`Access` means the
setting is absent. Vendor-specific pairings (amplitude against frequency, for
instance) are the driver's business, never this model's.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

__all__ = [
    "Access",
    "AmplitudeCapabilities",
    "AmplitudeUnit",
    "ArbCapabilities",
    "ArbMode",
    "BurstCapabilities",
    "BurstType",
    "CarrierCapabilities",
    "ChannelMode",
    "FrequencyLimits",
    "HarmonicCapabilities",
    "HarmonicType",
    "LoadCapabilities",
    "LoadMode",
    "ModulationCapabilities",
    "ModulationSource",
    "ModulationType",
    "ModulationWave",
    "OffsetCapabilities",
    "OutputCapabilities",
    "SignalGeneratorCapabilities",
    "SweepCapabilities",
    "SweepType",
    "TriggerCapabilities",
    "TriggerSource",
    "Waveform",
]


class Waveform(str, Enum):
    """Carrier waveform families."""

    SINE = "sine"
    SQUARE = "square"
    RAMP = "ramp"
    PULSE = "pulse"
    NOISE = "noise"
    DC = "dc"
    ARB = "arb"
    HARMONIC = "harmonic"


class AmplitudeUnit(str, Enum):
    """Units in which the device reports and accepts amplitude."""

    VPP = "vpp"
    VRMS = "vrms"
    DBM = "dbm"


class ChannelMode(str, Enum):
    """Active subsystem of a channel."""

    CONTINUOUS = "continuous"
    MODULATION = "modulation"
    SWEEP = "sweep"
    BURST = "burst"


class ModulationType(str, Enum):
    """Supported modulation and keying schemes."""

    AM = "am"
    FM = "fm"
    PM = "pm"
    ASK = "ask"
    FSK = "fsk"
    PSK = "psk"
    BPSK = "bpsk"
    QPSK = "qpsk"
    OSK = "osk"
    QAM = "qam"
    PWM = "pwm"
    SUM = "sum"


class ModulationSource(str, Enum):
    """Where the modulating signal comes from."""

    INTERNAL = "internal"
    EXTERNAL = "external"


class ModulationWave(str, Enum):
    """Shape of the internal modulating signal."""

    SINE = "sine"
    SQUARE = "square"
    RAMP_UP = "ramp_up"
    RAMP_DOWN = "ramp_down"
    NOISE = "noise"
    ARB = "arb"


class SweepType(str, Enum):
    """Sweep progression."""

    LINEAR = "linear"
    LOGARITHMIC = "logarithmic"


class BurstType(str, Enum):
    """Burst trigger mode."""

    N_CYCLE = "n_cycle"
    INFINITE = "infinite"
    GATE = "gate"


class HarmonicType(str, Enum):
    """Which harmonics are generated."""

    ODD = "odd"
    EVEN = "even"
    ALL = "all"
    USER = "user"


class ArbMode(str, Enum):
    """Arbitrary waveform playback mode."""

    DDS = "dds"


class TriggerSource(str, Enum):
    """Burst and sweep trigger origin."""

    INTERNAL = "internal"
    EXTERNAL = "external"
    MANUAL = "manual"


class LoadMode(str, Enum):
    """Termination seen by the output."""

    OHMS = "ohms"
    HIGH_Z = "high_z"


def _check_bounds(name: str, low: float, high: float) -> None:
    if low < 0:
        raise ValueError(f"{name} bounds must be non-negative, got ({low}, {high})")
    if low > high:
        raise ValueError(f"{name} bounds must be ordered, got ({low}, {high})")


@dataclass(frozen=True, slots=True)
class Access:
    """Read and write availability of a single setting."""

    read: bool = False
    write: bool = False

    def __bool__(self) -> bool:
        return self.read or self.write


@dataclass(frozen=True, slots=True)
class FrequencyLimits:
    """Frequency bounds per waveform, as ``(min_hz, max_hz)``."""

    sine_hz: tuple[float, float] = (0.0, 0.0)
    square_hz: tuple[float, float] = (0.0, 0.0)
    pulse_hz: tuple[float, float] = (0.0, 0.0)
    ramp_hz: tuple[float, float] = (0.0, 0.0)
    noise_hz: tuple[float, float] = (0.0, 0.0)
    arb_hz: tuple[float, float] = (0.0, 0.0)
    harmonic_hz: tuple[float, float] = (0.0, 0.0)

    def __post_init__(self) -> None:
        for name in (
            "sine_hz",
            "square_hz",
            "pulse_hz",
            "ramp_hz",
            "noise_hz",
            "arb_hz",
            "harmonic_hz",
        ):
            low, high = getattr(self, name)
            _check_bounds(f"frequency.{name.removesuffix('_hz')}", low, high)


@dataclass(frozen=True, slots=True)
class AmplitudeCapabilities:
    """Amplitude bounds in the device's native units."""

    min_value: float = 0.0
    max_value: float = 0.0
    units: tuple[AmplitudeUnit, ...] = ()
    access: Access = field(default_factory=Access)

    def __post_init__(self) -> None:
        _check_bounds("amplitude", self.min_value, self.max_value)


@dataclass(frozen=True, slots=True)
class OffsetCapabilities:
    """DC offset bounds; a negative minimum is legitimate."""

    min_v: float = 0.0
    max_v: float = 0.0
    access: Access = field(default_factory=Access)

    def __post_init__(self) -> None:
        if self.min_v > self.max_v:
            raise ValueError(
                f"offset bounds must be ordered, got ({self.min_v}, {self.max_v})"
            )


@dataclass(frozen=True, slots=True)
class CarrierCapabilities:
    """Waveform, frequency, level and shape settings of the carrier."""

    waveforms: tuple[Waveform, ...] = ()
    frequency: FrequencyLimits = field(default_factory=FrequencyLimits)
    amplitude: AmplitudeCapabilities = field(default_factory=AmplitudeCapabilities)
    offset: OffsetCapabilities = field(default_factory=OffsetCapabilities)
    phase_deg: tuple[float, float] = (0.0, 0.0)
    duty_percent: tuple[float, float] = (0.0, 0.0)
    symmetry_percent: tuple[float, float] = (0.0, 0.0)
    high_low: Access = field(default_factory=Access)
    period: Access = field(default_factory=Access)
    access: Access = field(default_factory=Access)

    def __post_init__(self) -> None:
        _check_bounds("carrier.phase", *self.phase_deg)
        _check_bounds("carrier.duty", *self.duty_percent)
        _check_bounds("carrier.symmetry", *self.symmetry_percent)


@dataclass(frozen=True, slots=True)
class LoadCapabilities:
    """Output termination settings."""

    min_ohm: float = 0.0
    max_ohm: float = 0.0
    high_z: Access = field(default_factory=Access)
    access: Access = field(default_factory=Access)

    def __post_init__(self) -> None:
        _check_bounds("load", self.min_ohm, self.max_ohm)


@dataclass(frozen=True, slots=True)
class OutputCapabilities:
    """Output enable, sync, termination and inversion."""

    enabled: Access = field(default_factory=Access)
    sync: Access = field(default_factory=Access)
    load: LoadCapabilities = field(default_factory=LoadCapabilities)
    invert: Access = field(default_factory=Access)


@dataclass(frozen=True, slots=True)
class ModulationCapabilities:
    """Modulation and keying settings."""

    types: tuple[ModulationType, ...] = ()
    sources: tuple[ModulationSource, ...] = ()
    waves: tuple[ModulationWave, ...] = ()
    frequency_hz: tuple[float, float] = (0.0, 0.0)
    depth_percent: tuple[float, float] = (0.0, 0.0)
    access: Access = field(default_factory=Access)

    def __post_init__(self) -> None:
        _check_bounds("modulation.frequency", *self.frequency_hz)
        _check_bounds("modulation.depth", *self.depth_percent)


@dataclass(frozen=True, slots=True)
class SweepCapabilities:
    """Frequency sweep settings."""

    types: tuple[SweepType, ...] = ()
    time_s: tuple[float, float] = (0.0, 0.0)
    access: Access = field(default_factory=Access)

    def __post_init__(self) -> None:
        _check_bounds("sweep.time", *self.time_s)


@dataclass(frozen=True, slots=True)
class BurstCapabilities:
    """Burst settings."""

    types: tuple[BurstType, ...] = ()
    period_s: tuple[float, float] = (0.0, 0.0)
    cycles: tuple[int, int] = (0, 0)
    phase_deg: tuple[float, float] = (0.0, 0.0)
    access: Access = field(default_factory=Access)

    def __post_init__(self) -> None:
        _check_bounds("burst.period", *self.period_s)
        _check_bounds("burst.cycles", *self.cycles)
        _check_bounds("burst.phase", *self.phase_deg)


@dataclass(frozen=True, slots=True)
class HarmonicCapabilities:
    """Harmonic generation settings."""

    types: tuple[HarmonicType, ...] = ()
    orders: tuple[int, int] = (0, 0)
    access: Access = field(default_factory=Access)

    def __post_init__(self) -> None:
        _check_bounds("harmonic.orders", *self.orders)


@dataclass(frozen=True, slots=True)
class ArbCapabilities:
    """Arbitrary waveform playback and upload."""

    modes: tuple[ArbMode, ...] = ()
    upload: Access = field(default_factory=Access)
    access: Access = field(default_factory=Access)


@dataclass(frozen=True, slots=True)
class TriggerCapabilities:
    """Trigger origin for burst and sweep."""

    sources: tuple[TriggerSource, ...] = ()
    access: Access = field(default_factory=Access)


@dataclass(frozen=True, slots=True)
class SignalGeneratorCapabilities:
    """Everything a driver claims to support, grouped by subsystem."""

    channel_count: int = 0
    carrier: CarrierCapabilities = field(default_factory=CarrierCapabilities)
    output: OutputCapabilities = field(default_factory=OutputCapabilities)
    modulation: ModulationCapabilities = field(default_factory=ModulationCapabilities)
    sweep: SweepCapabilities = field(default_factory=SweepCapabilities)
    burst: BurstCapabilities = field(default_factory=BurstCapabilities)
    harmonic: HarmonicCapabilities = field(default_factory=HarmonicCapabilities)
    arb: ArbCapabilities = field(default_factory=ArbCapabilities)
    trigger: TriggerCapabilities = field(default_factory=TriggerCapabilities)

    def __post_init__(self) -> None:
        if self.channel_count < 0:
            raise ValueError(
                f"channel_count must be non-negative, got {self.channel_count}"
            )

    @property
    def waveforms(self) -> tuple[Waveform, ...]:
        return self.carrier.waveforms

    @property
    def modulation_types(self) -> tuple[ModulationType, ...]:
        return self.modulation.types

    @property
    def amplitude_units(self) -> tuple[AmplitudeUnit, ...]:
        return self.carrier.amplitude.units

    @property
    def supports_output_sync(self) -> bool:
        return bool(self.output.sync)

    @property
    def supports_invert(self) -> bool:
        return bool(self.output.invert)

    @property
    def supports_load_high_z(self) -> bool:
        return bool(self.output.load.high_z)

    @property
    def supports_sweep(self) -> bool:
        return bool(self.sweep.access)

    @property
    def supports_burst(self) -> bool:
        return bool(self.burst.access)

    @property
    def supports_harmonic(self) -> bool:
        return bool(self.harmonic.access)

    @property
    def supports_arb(self) -> bool:
        return bool(self.arb.access)

    @property
    def supports_trigger(self) -> bool:
        return bool(self.trigger.access)
