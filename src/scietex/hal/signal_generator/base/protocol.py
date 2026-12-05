"""Async driver contract for signal generators and its no-op base.

The protocol declares the whole surface: lifecycle, system queries, and a
get/set pair per settings group. Optional methods that a driver does not
implement raise :class:`UnsupportedCapabilityError`, which is also a
``NotImplementedError``. Capability flags are synchronous properties derived
from :attr:`SignalGeneratorProtocol.capabilities`; they never touch the bus.
"""

from __future__ import annotations

from collections.abc import Sequence
from types import TracebackType
from typing import ClassVar, Protocol, runtime_checkable

from .capabilities import (
    AmplitudeUnit,
    ArbMode,
    BurstType,
    ChannelMode,
    HarmonicType,
    ModulationSource,
    ModulationType,
    ModulationWave,
    SignalGeneratorCapabilities,
    SweepType,
    TriggerSource,
    Waveform,
)
from .data import DeviceIdentity, GeneratorState, OutputLoad, SystemInfo
from .errors import ScpiError, UnsupportedCapabilityError

__all__ = ["BaseSignalGenerator", "SignalGeneratorProtocol"]


@runtime_checkable
class SignalGeneratorProtocol(Protocol):
    """The full async surface every signal generator driver implements."""

    capabilities: ClassVar[SignalGeneratorCapabilities]

    async def connect(self) -> bool | None: ...

    async def close(self) -> None: ...

    async def __aenter__(self) -> SignalGeneratorProtocol: ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...

    async def identify(self) -> DeviceIdentity: ...

    async def read_system_info(self) -> SystemInfo: ...

    async def read_error(self) -> ScpiError: ...

    async def drain_errors(self) -> tuple[ScpiError, ...]: ...

    async def read_state(self, channel: int | None = None) -> GeneratorState: ...

    async def get_waveform(self, channel: int) -> Waveform: ...

    async def set_waveform(self, channel: int, waveform: Waveform) -> None: ...

    async def get_frequency_hz(self, channel: int) -> float: ...

    async def set_frequency_hz(self, channel: int, hz: float) -> None: ...

    async def get_period_s(self, channel: int) -> float: ...

    async def set_period_s(self, channel: int, seconds: float) -> None: ...

    async def get_amplitude(self, channel: int) -> float: ...

    async def set_amplitude(self, channel: int, value: float) -> None: ...

    async def get_amplitude_unit(self, channel: int) -> AmplitudeUnit: ...

    async def set_amplitude_unit(self, channel: int, unit: AmplitudeUnit) -> None: ...

    async def get_offset_v(self, channel: int) -> float: ...

    async def set_offset_v(self, channel: int, volts: float) -> None: ...

    async def get_phase_deg(self, channel: int) -> float: ...

    async def set_phase_deg(self, channel: int, degrees: float) -> None: ...

    async def get_high_level_v(self, channel: int) -> float: ...

    async def set_high_level_v(self, channel: int, volts: float) -> None: ...

    async def get_low_level_v(self, channel: int) -> float: ...

    async def set_low_level_v(self, channel: int, volts: float) -> None: ...

    async def get_duty_percent(self, channel: int) -> float: ...

    async def set_duty_percent(self, channel: int, percent: float) -> None: ...

    async def get_symmetry_percent(self, channel: int) -> float: ...

    async def set_symmetry_percent(self, channel: int, percent: float) -> None: ...

    async def get_output_enabled(self, channel: int) -> bool: ...

    async def set_output_enabled(self, channel: int, enabled: bool) -> None: ...

    async def get_output_sync(self) -> bool: ...

    async def set_output_sync(self, enabled: bool) -> None: ...

    async def get_load(self, channel: int) -> OutputLoad: ...

    async def set_load_ohm(self, channel: int, ohms: float) -> None: ...

    async def set_load_high_z(self, channel: int) -> None: ...

    async def get_inverted(self, channel: int) -> bool: ...

    async def set_inverted(self, channel: int, inverted: bool) -> None: ...

    async def get_channel_mode(self, channel: int) -> ChannelMode: ...

    async def get_modulation_type(self, channel: int) -> ModulationType: ...

    async def set_modulation_type(self, channel: int, kind: ModulationType) -> None: ...

    async def get_modulation_source(self, channel: int) -> ModulationSource: ...

    async def set_modulation_source(
        self, channel: int, source: ModulationSource
    ) -> None: ...

    async def get_modulation_wave(self, channel: int) -> ModulationWave: ...

    async def set_modulation_wave(self, channel: int, wave: ModulationWave) -> None: ...

    async def get_modulation_frequency_hz(self, channel: int) -> float: ...

    async def set_modulation_frequency_hz(self, channel: int, hz: float) -> None: ...

    async def get_modulation_depth_percent(self, channel: int) -> float: ...

    async def set_modulation_depth_percent(
        self, channel: int, percent: float
    ) -> None: ...

    async def get_modulation_arb_name(self, channel: int) -> str: ...

    async def get_fsk_frequency_hz(self, channel: int) -> float: ...

    async def set_fsk_frequency_hz(self, channel: int, hz: float) -> None: ...

    async def get_psk_phase_deg(self, channel: int) -> float: ...

    async def set_psk_phase_deg(self, channel: int, degrees: float) -> None: ...

    async def get_pwm_duty_percent(self, channel: int) -> float: ...

    async def set_pwm_duty_percent(self, channel: int, percent: float) -> None: ...

    async def get_sweep_type(self, channel: int) -> SweepType: ...

    async def set_sweep_type(self, channel: int, kind: SweepType) -> None: ...

    async def get_sweep_time_s(self, channel: int) -> float: ...

    async def set_sweep_time_s(self, channel: int, seconds: float) -> None: ...

    async def get_sweep_start_hz(self, channel: int) -> float: ...

    async def set_sweep_start_hz(self, channel: int, hz: float) -> None: ...

    async def get_sweep_stop_hz(self, channel: int) -> float: ...

    async def set_sweep_stop_hz(self, channel: int, hz: float) -> None: ...

    async def get_burst_type(self, channel: int) -> BurstType: ...

    async def set_burst_type(self, channel: int, kind: BurstType) -> None: ...

    async def get_burst_period_s(self, channel: int) -> float: ...

    async def set_burst_period_s(self, channel: int, seconds: float) -> None: ...

    async def get_burst_phase_deg(self, channel: int) -> float: ...

    async def set_burst_phase_deg(self, channel: int, degrees: float) -> None: ...

    async def get_burst_cycles(self, channel: int) -> int: ...

    async def set_burst_cycles(self, channel: int, cycles: int) -> None: ...

    async def get_harmonic_type(self, channel: int) -> HarmonicType: ...

    async def set_harmonic_type(self, channel: int, kind: HarmonicType) -> None: ...

    async def get_harmonic_order(self, channel: int) -> int: ...

    async def set_harmonic_order(self, channel: int, order: int) -> None: ...

    async def get_arb_mode(self, channel: int) -> ArbMode: ...

    async def set_arb_mode(self, channel: int, mode: ArbMode) -> None: ...

    async def get_trigger_source(self, channel: int) -> TriggerSource: ...

    async def set_trigger_source(self, channel: int, source: TriggerSource) -> None: ...

    async def upload_arb(
        self, channel: int, name: str, samples: Sequence[float]
    ) -> None: ...

    @property
    def supports_carrier(self) -> bool: ...

    @property
    def can_set_carrier(self) -> bool: ...

    @property
    def supports_frequency(self) -> bool: ...

    @property
    def can_set_frequency(self) -> bool: ...

    @property
    def supports_period(self) -> bool: ...

    @property
    def can_set_period(self) -> bool: ...

    @property
    def supports_amplitude(self) -> bool: ...

    @property
    def can_set_amplitude(self) -> bool: ...

    @property
    def supports_amplitude_unit(self) -> bool: ...

    @property
    def can_set_amplitude_unit(self) -> bool: ...

    @property
    def supports_offset(self) -> bool: ...

    @property
    def can_set_offset(self) -> bool: ...

    @property
    def supports_phase(self) -> bool: ...

    @property
    def can_set_phase(self) -> bool: ...

    @property
    def supports_high_low(self) -> bool: ...

    @property
    def can_set_high_low(self) -> bool: ...

    @property
    def supports_duty(self) -> bool: ...

    @property
    def can_set_duty(self) -> bool: ...

    @property
    def supports_symmetry(self) -> bool: ...

    @property
    def can_set_symmetry(self) -> bool: ...

    @property
    def supports_output(self) -> bool: ...

    @property
    def can_set_output(self) -> bool: ...

    @property
    def supports_sync(self) -> bool: ...

    @property
    def can_set_sync(self) -> bool: ...

    @property
    def supports_load(self) -> bool: ...

    @property
    def can_set_load(self) -> bool: ...

    @property
    def supports_high_z(self) -> bool: ...

    @property
    def can_set_high_z(self) -> bool: ...

    @property
    def supports_invert(self) -> bool: ...

    @property
    def can_set_invert(self) -> bool: ...

    @property
    def supports_modulation(self) -> bool: ...

    @property
    def can_set_modulation(self) -> bool: ...

    @property
    def supports_fsk(self) -> bool: ...

    @property
    def can_set_fsk(self) -> bool: ...

    @property
    def supports_psk(self) -> bool: ...

    @property
    def can_set_psk(self) -> bool: ...

    @property
    def supports_pwm(self) -> bool: ...

    @property
    def can_set_pwm(self) -> bool: ...

    @property
    def supports_sweep(self) -> bool: ...

    @property
    def can_set_sweep(self) -> bool: ...

    @property
    def supports_burst(self) -> bool: ...

    @property
    def can_set_burst(self) -> bool: ...

    @property
    def supports_harmonic(self) -> bool: ...

    @property
    def can_set_harmonic(self) -> bool: ...

    @property
    def supports_arb(self) -> bool: ...

    @property
    def can_set_arb(self) -> bool: ...

    @property
    def supports_arb_upload(self) -> bool: ...

    @property
    def can_upload_arb(self) -> bool: ...

    @property
    def supports_trigger(self) -> bool: ...

    @property
    def can_set_trigger(self) -> bool: ...


def _has_bounds(bounds: tuple[float, float]) -> bool:
    return bounds[0] < bounds[1]


class BaseSignalGenerator:
    """No-op implementation of the contract, meant to be subclassed.

    Every query and setter raises :class:`UnsupportedCapabilityError` naming the
    capability path, so an unimplemented feature fails loudly instead of
    silently pretending to work. The context-manager pair and the capability
    properties are real; a driver overrides :attr:`capabilities` and the methods
    it supports.
    """

    label: str = "signal_generator"
    display_name: str = "signal generator"
    capabilities: ClassVar[SignalGeneratorCapabilities] = SignalGeneratorCapabilities()

    def _unsupported(self, method: str, capability: str) -> UnsupportedCapabilityError:
        return UnsupportedCapabilityError(
            f"{self.display_name} does not implement {method}(); "
            f"capability: {capability}"
        )

    def _require_channel(self, channel: int) -> None:
        if not 1 <= channel <= self.capabilities.channel_count:
            raise ValueError(
                f"channel must be in 1..{self.capabilities.channel_count}, "
                f"got {channel!r}"
            )

    async def connect(self) -> bool | None:
        raise self._unsupported("connect", "transport")

    async def close(self) -> None:
        return None

    async def __aenter__(self) -> BaseSignalGenerator:
        await self.connect()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.close()

    async def identify(self) -> DeviceIdentity:
        raise self._unsupported("identify", "identity")

    async def read_system_info(self) -> SystemInfo:
        raise self._unsupported("read_system_info", "system")

    async def read_error(self) -> ScpiError:
        raise self._unsupported("read_error", "system.error")

    async def drain_errors(self) -> tuple[ScpiError, ...]:
        raise self._unsupported("drain_errors", "system.error")

    async def read_state(self, channel: int | None = None) -> GeneratorState:
        if channel is not None:
            self._require_channel(channel)
        raise self._unsupported("read_state", "state")

    async def get_waveform(self, channel: int) -> Waveform:
        self._require_channel(channel)
        raise self._unsupported("get_waveform", "carrier.waveform")

    async def set_waveform(self, channel: int, waveform: Waveform) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_waveform", "carrier.waveform")

    async def get_frequency_hz(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_frequency_hz", "carrier.frequency")

    async def set_frequency_hz(self, channel: int, hz: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_frequency_hz", "carrier.frequency")

    async def get_period_s(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_period_s", "carrier.period")

    async def set_period_s(self, channel: int, seconds: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_period_s", "carrier.period")

    async def get_amplitude(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_amplitude", "carrier.amplitude")

    async def set_amplitude(self, channel: int, value: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_amplitude", "carrier.amplitude")

    async def get_amplitude_unit(self, channel: int) -> AmplitudeUnit:
        self._require_channel(channel)
        raise self._unsupported("get_amplitude_unit", "carrier.amplitude.unit")

    async def set_amplitude_unit(self, channel: int, unit: AmplitudeUnit) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_amplitude_unit", "carrier.amplitude.unit")

    async def get_offset_v(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_offset_v", "carrier.offset")

    async def set_offset_v(self, channel: int, volts: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_offset_v", "carrier.offset")

    async def get_phase_deg(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_phase_deg", "carrier.phase")

    async def set_phase_deg(self, channel: int, degrees: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_phase_deg", "carrier.phase")

    async def get_high_level_v(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_high_level_v", "carrier.high_level")

    async def set_high_level_v(self, channel: int, volts: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_high_level_v", "carrier.high_level")

    async def get_low_level_v(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_low_level_v", "carrier.low_level")

    async def set_low_level_v(self, channel: int, volts: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_low_level_v", "carrier.low_level")

    async def get_duty_percent(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_duty_percent", "carrier.duty")

    async def set_duty_percent(self, channel: int, percent: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_duty_percent", "carrier.duty")

    async def get_symmetry_percent(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_symmetry_percent", "carrier.symmetry")

    async def set_symmetry_percent(self, channel: int, percent: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_symmetry_percent", "carrier.symmetry")

    async def get_output_enabled(self, channel: int) -> bool:
        self._require_channel(channel)
        raise self._unsupported("get_output_enabled", "output.enabled")

    async def set_output_enabled(self, channel: int, enabled: bool) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_output_enabled", "output.enabled")

    async def get_output_sync(self) -> bool:
        raise self._unsupported("get_output_sync", "output.sync")

    async def set_output_sync(self, enabled: bool) -> None:
        raise self._unsupported("set_output_sync", "output.sync")

    async def get_load(self, channel: int) -> OutputLoad:
        self._require_channel(channel)
        raise self._unsupported("get_load", "output.load")

    async def set_load_ohm(self, channel: int, ohms: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_load_ohm", "output.load")

    async def set_load_high_z(self, channel: int) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_load_high_z", "output.load.high_z")

    async def get_inverted(self, channel: int) -> bool:
        self._require_channel(channel)
        raise self._unsupported("get_inverted", "output.invert")

    async def set_inverted(self, channel: int, inverted: bool) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_inverted", "output.invert")

    async def get_channel_mode(self, channel: int) -> ChannelMode:
        self._require_channel(channel)
        raise self._unsupported("get_channel_mode", "output.mode")

    async def get_modulation_type(self, channel: int) -> ModulationType:
        self._require_channel(channel)
        raise self._unsupported("get_modulation_type", "modulation.type")

    async def set_modulation_type(self, channel: int, kind: ModulationType) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_modulation_type", "modulation.type")

    async def get_modulation_source(self, channel: int) -> ModulationSource:
        self._require_channel(channel)
        raise self._unsupported("get_modulation_source", "modulation.source")

    async def set_modulation_source(
        self, channel: int, source: ModulationSource
    ) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_modulation_source", "modulation.source")

    async def get_modulation_wave(self, channel: int) -> ModulationWave:
        self._require_channel(channel)
        raise self._unsupported("get_modulation_wave", "modulation.wave")

    async def set_modulation_wave(self, channel: int, wave: ModulationWave) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_modulation_wave", "modulation.wave")

    async def get_modulation_frequency_hz(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_modulation_frequency_hz", "modulation.frequency")

    async def set_modulation_frequency_hz(self, channel: int, hz: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_modulation_frequency_hz", "modulation.frequency")

    async def get_modulation_depth_percent(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_modulation_depth_percent", "modulation.depth")

    async def set_modulation_depth_percent(self, channel: int, percent: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_modulation_depth_percent", "modulation.depth")

    async def get_modulation_arb_name(self, channel: int) -> str:
        self._require_channel(channel)
        raise self._unsupported("get_modulation_arb_name", "modulation.arb")

    async def get_fsk_frequency_hz(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_fsk_frequency_hz", "modulation.fsk")

    async def set_fsk_frequency_hz(self, channel: int, hz: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_fsk_frequency_hz", "modulation.fsk")

    async def get_psk_phase_deg(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_psk_phase_deg", "modulation.psk")

    async def set_psk_phase_deg(self, channel: int, degrees: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_psk_phase_deg", "modulation.psk")

    async def get_pwm_duty_percent(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_pwm_duty_percent", "modulation.pwm")

    async def set_pwm_duty_percent(self, channel: int, percent: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_pwm_duty_percent", "modulation.pwm")

    async def get_sweep_type(self, channel: int) -> SweepType:
        self._require_channel(channel)
        raise self._unsupported("get_sweep_type", "sweep.type")

    async def set_sweep_type(self, channel: int, kind: SweepType) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_sweep_type", "sweep.type")

    async def get_sweep_time_s(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_sweep_time_s", "sweep.time")

    async def set_sweep_time_s(self, channel: int, seconds: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_sweep_time_s", "sweep.time")

    async def get_sweep_start_hz(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_sweep_start_hz", "sweep.start")

    async def set_sweep_start_hz(self, channel: int, hz: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_sweep_start_hz", "sweep.start")

    async def get_sweep_stop_hz(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_sweep_stop_hz", "sweep.stop")

    async def set_sweep_stop_hz(self, channel: int, hz: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_sweep_stop_hz", "sweep.stop")

    async def get_burst_type(self, channel: int) -> BurstType:
        self._require_channel(channel)
        raise self._unsupported("get_burst_type", "burst.type")

    async def set_burst_type(self, channel: int, kind: BurstType) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_burst_type", "burst.type")

    async def get_burst_period_s(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_burst_period_s", "burst.period")

    async def set_burst_period_s(self, channel: int, seconds: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_burst_period_s", "burst.period")

    async def get_burst_phase_deg(self, channel: int) -> float:
        self._require_channel(channel)
        raise self._unsupported("get_burst_phase_deg", "burst.phase")

    async def set_burst_phase_deg(self, channel: int, degrees: float) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_burst_phase_deg", "burst.phase")

    async def get_burst_cycles(self, channel: int) -> int:
        self._require_channel(channel)
        raise self._unsupported("get_burst_cycles", "burst.cycles")

    async def set_burst_cycles(self, channel: int, cycles: int) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_burst_cycles", "burst.cycles")

    async def get_harmonic_type(self, channel: int) -> HarmonicType:
        self._require_channel(channel)
        raise self._unsupported("get_harmonic_type", "harmonic.type")

    async def set_harmonic_type(self, channel: int, kind: HarmonicType) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_harmonic_type", "harmonic.type")

    async def get_harmonic_order(self, channel: int) -> int:
        self._require_channel(channel)
        raise self._unsupported("get_harmonic_order", "harmonic.order")

    async def set_harmonic_order(self, channel: int, order: int) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_harmonic_order", "harmonic.order")

    async def get_arb_mode(self, channel: int) -> ArbMode:
        self._require_channel(channel)
        raise self._unsupported("get_arb_mode", "arb.mode")

    async def set_arb_mode(self, channel: int, mode: ArbMode) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_arb_mode", "arb.mode")

    async def get_trigger_source(self, channel: int) -> TriggerSource:
        self._require_channel(channel)
        raise self._unsupported("get_trigger_source", "trigger.source")

    async def set_trigger_source(self, channel: int, source: TriggerSource) -> None:
        self._require_channel(channel)
        raise self._unsupported("set_trigger_source", "trigger.source")

    async def upload_arb(
        self, channel: int, name: str, samples: Sequence[float]
    ) -> None:
        self._require_channel(channel)
        raise self._unsupported("upload_arb", "arb.upload")

    @property
    def supports_carrier(self) -> bool:
        return self.capabilities.carrier.access.read

    @property
    def can_set_carrier(self) -> bool:
        return self.capabilities.carrier.access.write

    @property
    def supports_frequency(self) -> bool:
        return self.capabilities.carrier.access.read

    @property
    def can_set_frequency(self) -> bool:
        return self.capabilities.carrier.access.write

    @property
    def supports_period(self) -> bool:
        return self.capabilities.carrier.period.read

    @property
    def can_set_period(self) -> bool:
        return self.capabilities.carrier.period.write

    @property
    def supports_amplitude(self) -> bool:
        return self.capabilities.carrier.amplitude.access.read

    @property
    def can_set_amplitude(self) -> bool:
        return self.capabilities.carrier.amplitude.access.write

    @property
    def supports_amplitude_unit(self) -> bool:
        return self.capabilities.carrier.amplitude.access.read and bool(
            self.capabilities.carrier.amplitude.units
        )

    @property
    def can_set_amplitude_unit(self) -> bool:
        return self.capabilities.carrier.amplitude.access.write and bool(
            self.capabilities.carrier.amplitude.units
        )

    @property
    def supports_offset(self) -> bool:
        return self.capabilities.carrier.offset.access.read

    @property
    def can_set_offset(self) -> bool:
        return self.capabilities.carrier.offset.access.write

    @property
    def supports_phase(self) -> bool:
        carrier = self.capabilities.carrier
        return carrier.access.read and _has_bounds(carrier.phase_deg)

    @property
    def can_set_phase(self) -> bool:
        carrier = self.capabilities.carrier
        return carrier.access.write and _has_bounds(carrier.phase_deg)

    @property
    def supports_high_low(self) -> bool:
        return self.capabilities.carrier.high_low.read

    @property
    def can_set_high_low(self) -> bool:
        return self.capabilities.carrier.high_low.write

    @property
    def supports_duty(self) -> bool:
        carrier = self.capabilities.carrier
        return carrier.access.read and _has_bounds(carrier.duty_percent)

    @property
    def can_set_duty(self) -> bool:
        carrier = self.capabilities.carrier
        return carrier.access.write and _has_bounds(carrier.duty_percent)

    @property
    def supports_symmetry(self) -> bool:
        carrier = self.capabilities.carrier
        return carrier.access.read and _has_bounds(carrier.symmetry_percent)

    @property
    def can_set_symmetry(self) -> bool:
        carrier = self.capabilities.carrier
        return carrier.access.write and _has_bounds(carrier.symmetry_percent)

    @property
    def supports_output(self) -> bool:
        return self.capabilities.output.enabled.read

    @property
    def can_set_output(self) -> bool:
        return self.capabilities.output.enabled.write

    @property
    def supports_sync(self) -> bool:
        return self.capabilities.output.sync.read

    @property
    def can_set_sync(self) -> bool:
        return self.capabilities.output.sync.write

    @property
    def supports_load(self) -> bool:
        return self.capabilities.output.load.access.read

    @property
    def can_set_load(self) -> bool:
        return self.capabilities.output.load.access.write

    @property
    def supports_high_z(self) -> bool:
        return self.capabilities.output.load.high_z.read

    @property
    def can_set_high_z(self) -> bool:
        return self.capabilities.output.load.high_z.write

    @property
    def supports_invert(self) -> bool:
        return self.capabilities.output.invert.read

    @property
    def can_set_invert(self) -> bool:
        return self.capabilities.output.invert.write

    @property
    def supports_modulation(self) -> bool:
        return self.capabilities.modulation.access.read

    @property
    def can_set_modulation(self) -> bool:
        return self.capabilities.modulation.access.write

    @property
    def supports_fsk(self) -> bool:
        modulation = self.capabilities.modulation
        return modulation.access.read and ModulationType.FSK in modulation.types

    @property
    def can_set_fsk(self) -> bool:
        modulation = self.capabilities.modulation
        return modulation.access.write and ModulationType.FSK in modulation.types

    @property
    def supports_psk(self) -> bool:
        modulation = self.capabilities.modulation
        return modulation.access.read and ModulationType.PSK in modulation.types

    @property
    def can_set_psk(self) -> bool:
        modulation = self.capabilities.modulation
        return modulation.access.write and ModulationType.PSK in modulation.types

    @property
    def supports_pwm(self) -> bool:
        modulation = self.capabilities.modulation
        return modulation.access.read and ModulationType.PWM in modulation.types

    @property
    def can_set_pwm(self) -> bool:
        modulation = self.capabilities.modulation
        return modulation.access.write and ModulationType.PWM in modulation.types

    @property
    def supports_sweep(self) -> bool:
        return self.capabilities.sweep.access.read

    @property
    def can_set_sweep(self) -> bool:
        return self.capabilities.sweep.access.write

    @property
    def supports_burst(self) -> bool:
        return self.capabilities.burst.access.read

    @property
    def can_set_burst(self) -> bool:
        return self.capabilities.burst.access.write

    @property
    def supports_harmonic(self) -> bool:
        return self.capabilities.harmonic.access.read

    @property
    def can_set_harmonic(self) -> bool:
        return self.capabilities.harmonic.access.write

    @property
    def supports_arb(self) -> bool:
        return self.capabilities.arb.access.read

    @property
    def can_set_arb(self) -> bool:
        return self.capabilities.arb.access.write

    @property
    def supports_arb_upload(self) -> bool:
        return self.capabilities.arb.upload.read

    @property
    def can_upload_arb(self) -> bool:
        return self.capabilities.arb.upload.write

    @property
    def supports_trigger(self) -> bool:
        return self.capabilities.trigger.access.read

    @property
    def can_set_trigger(self) -> bool:
        return self.capabilities.trigger.access.write
