"""Immutable state snapshots returned by the driver contract.

Every field defaults to ``None``, which means "the device did not report this
value" -- never zero, false or an empty string. Absence and a real zero must stay
distinguishable, because both are meaningful on a signal generator.
"""

from __future__ import annotations

from msgspec import Struct

from .capabilities import (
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

__all__ = [
    "BurstState",
    "CarrierState",
    "ChannelState",
    "DeviceIdentity",
    "GeneratorState",
    "HarmonicState",
    "ModulationState",
    "OutputLoad",
    "OutputState",
    "SignalGeneratorState",
    "SweepState",
    "SystemInfo",
    "SystemState",
]


class OutputLoad(Struct, frozen=True, kw_only=True):
    """Termination as read from the device."""

    mode: LoadMode = LoadMode.OHMS
    ohms: float | None = None


class DeviceIdentity(Struct, frozen=True, kw_only=True):
    """Parsed ``*IDN?`` response."""

    vendor: str | None = None
    model: str | None = None
    serial: str | None = None
    firmware: str | None = None
    raw: str = ""

    @property
    def manufacturer(self) -> str | None:
        """Alias for :attr:`vendor`."""
        return self.vendor


class SystemInfo(Struct, frozen=True, kw_only=True):
    """Parsed ``:SYSTem:INFO?`` response."""

    build_date: str | None = None
    firmware: str | None = None
    hardware: str | None = None
    device_type: str | None = None
    family: str | None = None
    max_frequency: str | None = None
    reserved: str | None = None
    raw: str = ""


class SystemState(Struct, frozen=True, kw_only=True):
    """Front-panel and firmware settings."""

    language: str | None = None
    beep_enabled: bool | None = None
    keys_locked: bool | None = None
    info: SystemInfo | None = None


class CarrierState(Struct, frozen=True, kw_only=True):
    """Carrier waveform, frequency and level."""

    waveform: Waveform | None = None
    frequency_hz: float | None = None
    period_s: float | None = None
    amplitude: float | None = None
    amplitude_unit: AmplitudeUnit | None = None
    offset_v: float | None = None
    phase_deg: float | None = None
    high_level_v: float | None = None
    low_level_v: float | None = None
    duty_percent: float | None = None
    symmetry_percent: float | None = None
    arb_name: str | None = None


class OutputState(Struct, frozen=True, kw_only=True):
    """Output enable, sync, termination and inversion."""

    enabled: bool | None = None
    sync_enabled: bool | None = None
    load: OutputLoad | None = None
    inverted: bool | None = None


class ModulationState(Struct, frozen=True, kw_only=True):
    """Modulation and keying settings."""

    type: ModulationType | None = None
    source: ModulationSource | None = None
    wave: ModulationWave | None = None
    frequency_hz: float | None = None
    depth_percent: float | None = None
    arb_name: str | None = None
    fsk_frequency_hz: float | None = None
    psk_phase_deg: float | None = None
    pwm_duty_percent: float | None = None


class SweepState(Struct, frozen=True, kw_only=True):
    """Frequency sweep settings."""

    type: SweepType | None = None
    time_s: float | None = None
    start_hz: float | None = None
    stop_hz: float | None = None


class BurstState(Struct, frozen=True, kw_only=True):
    """Burst settings."""

    type: BurstType | None = None
    period_s: float | None = None
    phase_deg: float | None = None
    cycles: int | None = None


class HarmonicState(Struct, frozen=True, kw_only=True):
    """Harmonic generation settings."""

    type: HarmonicType | None = None
    order: int | None = None


class ChannelState(Struct, frozen=True, kw_only=True):
    """Complete snapshot of one channel."""

    channel: int
    mode: ChannelMode | None = None
    carrier: CarrierState = CarrierState()
    output: OutputState = OutputState()
    modulation: ModulationState = ModulationState()
    sweep: SweepState = SweepState()
    burst: BurstState = BurstState()
    harmonic: HarmonicState = HarmonicState()
    arb_mode: ArbMode | None = None
    trigger_source: TriggerSource | None = None


class GeneratorState(Struct, frozen=True, kw_only=True):
    """Identity, system settings and per-channel snapshots."""

    identity: DeviceIdentity | None = None
    system: SystemState | None = None
    channels: tuple[ChannelState, ...] = ()


# The contract exposes the snapshot under both its short and long names.
SignalGeneratorState = GeneratorState
