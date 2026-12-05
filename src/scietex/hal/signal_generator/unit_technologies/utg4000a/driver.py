"""Async driver for the Uni-T UTG4000A family.

The family shares one SCPI tree: two channels under ``:CHANnel{n}:BASE``, plus
the output, modulation, sweep, burst, harmonic, arbitrary and trigger
subsystems. :class:`UTG4000AFamily` implements the whole
:class:`~...base.protocol.SignalGeneratorProtocol` surface over a
:class:`~...transport.scpi.ScpiClient`; :class:`UTG4162A` binds the bench unit's
capability profile and identity.

The table in :mod:`.commands` is the documented dialect. The bench firmware
rejects the global ``:OUTPut:SYNC`` form, so the two output-sync methods below
address the per-channel leaf instead; that is the only driver-level deviation.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from types import TracebackType
from typing import ClassVar, Generic, TypeVar

from ...base.capabilities import (
    AmplitudeUnit,
    ArbMode,
    BurstType,
    ChannelMode,
    HarmonicType,
    LoadMode,
    ModulationSource,
    ModulationType,
    ModulationWave,
    SignalGeneratorCapabilities,
    SweepType,
    TriggerSource,
    Waveform,
)
from ...base.data import (
    BurstState,
    CarrierState,
    ChannelState,
    DeviceIdentity,
    GeneratorState,
    HarmonicState,
    ModulationState,
    OutputLoad,
    OutputState,
    SweepState,
    SystemInfo,
    SystemState,
)
from ...base.errors import (
    ScpiCommandError,
    ScpiError,
    ScpiParseError,
    TransportError,
    UnsupportedCapabilityError,
)
from ...base.parsing import (
    format_scpi,
    parse_bool,
    parse_enum,
    parse_scpi_error,
    split_csv,
    unquote,
)
from ...base.protocol import BaseSignalGenerator
from ...transport.protocol import ScpiTransport
from ...transport.scpi import ScpiClient
from .commands import (
    AMPLITUDE_UNIT_ALIASES,
    AMPLITUDE_UNIT_WRITE_TOKENS,
    ARB_MODE_ALIASES,
    ARB_MODE_WRITE_TOKENS,
    BURST_TYPE_ALIASES,
    BURST_TYPE_WRITE_TOKENS,
    CHANNEL_COMMANDS,
    CHANNEL_MODE_ALIASES,
    HARMONIC_TYPE_ALIASES,
    HARMONIC_TYPE_WRITE_TOKENS,
    MODULATION_SOURCE_ALIASES,
    MODULATION_SOURCE_WRITE_TOKENS,
    MODULATION_TYPE_ALIASES,
    MODULATION_TYPE_WRITE_TOKENS,
    MODULATION_WAVE_ALIASES,
    MODULATION_WAVE_WRITE_TOKENS,
    SWEEP_TYPE_ALIASES,
    SWEEP_TYPE_WRITE_TOKENS,
    TRIGGER_SOURCE_ALIASES,
    TRIGGER_SOURCE_WRITE_TOKENS,
    WAVEFORM_ALIASES,
    WAVEFORM_WRITE_TOKENS,
    CommandSpec,
    channel_query,
    channel_write,
    system_command,
)
from .models import UTG4162A_CAPABILITIES

__all__ = ["UTG4000AFamily", "UTG4162A"]

E = TypeVar("E", bound=Enum)
T = TypeVar("T")

# The bench rejects the documented global ``:OUTPut:SYNC`` form. Its sibling
# leaf under the channel tree answers and accepts writes, so the global
# protocol methods address channel 1 as the representative channel.
_OUTPUT_SYNC_QUERY = ":CHANnel{n}:OUTPut:SYNC?"
_OUTPUT_SYNC_WRITE = ":CHANnel{n}:OUTPut:SYNC {value}"


@dataclass(frozen=True, slots=True)
class _EnumBinding(Generic[E]):
    """Everything one enum-valued command needs to parse and render."""

    spec: CommandSpec
    kind: type[E]
    aliases: Mapping[str, E]
    write_tokens: Mapping[E, str]


_WAVEFORM_ENUM = _EnumBinding(
    CHANNEL_COMMANDS["waveform"], Waveform, WAVEFORM_ALIASES, WAVEFORM_WRITE_TOKENS
)
_AMPLITUDE_UNIT_ENUM = _EnumBinding(
    CHANNEL_COMMANDS["amplitude_unit"],
    AmplitudeUnit,
    AMPLITUDE_UNIT_ALIASES,
    AMPLITUDE_UNIT_WRITE_TOKENS,
)
_CHANNEL_MODE_ENUM: _EnumBinding[ChannelMode] = _EnumBinding(
    CHANNEL_COMMANDS["mode"], ChannelMode, CHANNEL_MODE_ALIASES, {}
)
_MODULATION_TYPE_ENUM = _EnumBinding(
    CHANNEL_COMMANDS["mod_type"],
    ModulationType,
    MODULATION_TYPE_ALIASES,
    MODULATION_TYPE_WRITE_TOKENS,
)
_MODULATION_SOURCE_ENUM = _EnumBinding(
    CHANNEL_COMMANDS["mod_source"],
    ModulationSource,
    MODULATION_SOURCE_ALIASES,
    MODULATION_SOURCE_WRITE_TOKENS,
)
_MODULATION_WAVE_ENUM = _EnumBinding(
    CHANNEL_COMMANDS["mod_wave"],
    ModulationWave,
    MODULATION_WAVE_ALIASES,
    MODULATION_WAVE_WRITE_TOKENS,
)
_SWEEP_TYPE_ENUM = _EnumBinding(
    CHANNEL_COMMANDS["sweep_type"],
    SweepType,
    SWEEP_TYPE_ALIASES,
    SWEEP_TYPE_WRITE_TOKENS,
)
_BURST_TYPE_ENUM = _EnumBinding(
    CHANNEL_COMMANDS["burst_type"],
    BurstType,
    BURST_TYPE_ALIASES,
    BURST_TYPE_WRITE_TOKENS,
)
_HARMONIC_TYPE_ENUM = _EnumBinding(
    CHANNEL_COMMANDS["harmonic_type"],
    HarmonicType,
    HARMONIC_TYPE_ALIASES,
    HARMONIC_TYPE_WRITE_TOKENS,
)
_ARB_MODE_ENUM = _EnumBinding(
    CHANNEL_COMMANDS["arb_mode"], ArbMode, ARB_MODE_ALIASES, ARB_MODE_WRITE_TOKENS
)
_TRIGGER_SOURCE_ENUM = _EnumBinding(
    CHANNEL_COMMANDS["trigger_source"],
    TriggerSource,
    TRIGGER_SOURCE_ALIASES,
    TRIGGER_SOURCE_WRITE_TOKENS,
)


class UTG4000AFamily(BaseSignalGenerator):
    """Full protocol implementation for a UTG4000A-series generator.

    Args:
        host: Instrument address used when no transport is injected.
        transport: A ready byte pipe, used verbatim. Tests inject a fake here;
            the default builds a :class:`~...transport.vxi11.Vxi11Transport`.
        command_timeout_s: Per-operation timeout for the client and the default
            VXI-11 backend.

    The client is created on :meth:`connect` and polls ``:SYST:ERR?`` after
    every write, so a rejected setter raises :class:`ScpiCommandError` naming
    the offending command.
    """

    capabilities: ClassVar[SignalGeneratorCapabilities] = UTG4162A_CAPABILITIES
    label: str = "unit_technologies.utg4000a"
    display_name: str = "Uni-T UTG4000A family"

    def __init__(
        self,
        host: str = "192.168.0.134",
        *,
        transport: ScpiTransport | None = None,
        command_timeout_s: float = 2.0,
    ) -> None:
        self.host = host
        self._transport = transport
        self._command_timeout_s = command_timeout_s
        self._scpi: ScpiClient | None = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    async def connect(self) -> bool:
        """Open the byte pipe and build the SCPI client."""
        if self._scpi is not None:
            await self._scpi.open()
            return True
        transport = self._transport
        if transport is None:
            # Kept local so importing the driver never pulls in the VXI-11
            # adapter, matching the other optional transport backends.
            from ...transport.vxi11 import Vxi11Transport  # noqa: PLC0415

            transport = Vxi11Transport(
                self.host, command_timeout_s=self._command_timeout_s
            )
        self._scpi = ScpiClient(
            transport,
            timeout=self._command_timeout_s,
            check_errors=True,
        )
        await self._scpi.open()
        return True

    async def close(self) -> None:
        """Close the link. Safe to call more than once."""
        client, self._scpi = self._scpi, None
        if client is not None:
            await client.close()

    async def __aenter__(self) -> UTG4000AFamily:
        await self.connect()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.close()

    def _client(self) -> ScpiClient:
        if self._scpi is None:
            raise TransportError(
                "the driver is not connected; await connect() or use it as an "
                "async context manager"
            )
        return self._scpi

    # ------------------------------------------------------------------
    # Validation helpers
    # ------------------------------------------------------------------
    def _validate_channel(self, channel: int) -> None:
        if isinstance(channel, bool) or not isinstance(channel, int):
            raise ValueError(f"channel must be an integer, got {channel!r}")
        self._require_channel(channel)

    def _require(self, supported: bool, method: str, capability: str) -> None:
        if not supported:
            raise self._unsupported(method, capability)

    def _number(
        self,
        method: str,
        value: object,
        *,
        low: float | None = None,
        high: float | None = None,
    ) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{method}: expected a number, got {value!r}")
        number = float(value)
        if low is not None and number < low:
            raise ValueError(f"{method}: {number:g} is below the minimum {low:g}")
        if high is not None and number > high:
            raise ValueError(f"{method}: {number:g} is above the maximum {high:g}")
        return number

    def _integer(
        self,
        method: str,
        value: object,
        *,
        low: int | None = None,
        high: int | None = None,
    ) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{method}: expected an integer, got {value!r}")
        if low is not None and value < low:
            raise ValueError(f"{method}: {value} is below the minimum {low}")
        if high is not None and value > high:
            raise ValueError(f"{method}: {value} is above the maximum {high}")
        return value

    def _boolean(self, method: str, value: object) -> bool:
        if not isinstance(value, bool):
            raise ValueError(f"{method}: expected a bool, got {value!r}")
        return value

    def _max_frequency_hz(self) -> float:
        bands = self.capabilities.carrier.frequency
        return max(
            bands.sine_hz[1],
            bands.square_hz[1],
            bands.pulse_hz[1],
            bands.ramp_hz[1],
            bands.noise_hz[1],
            bands.arb_hz[1],
            bands.harmonic_hz[1],
        )

    @staticmethod
    def _member(binding: _EnumBinding[E], value: object) -> E:
        if isinstance(value, binding.kind):
            return value
        if not isinstance(value, str):
            raise ValueError(
                f"expected a {binding.kind.__name__} or its name, got {value!r}"
            )
        text = value.strip()
        # Device tokens first, so ``"square"`` and ``"LINE"`` resolve as the
        # table spells them rather than only through Python member names.
        canonical = {item.upper(): item for item in binding.spec.enum_values}.get(
            text.upper()
        )
        if canonical is not None:
            try:
                return parse_enum(canonical, binding.kind, binding.aliases)
            except ScpiParseError:
                pass
        try:
            return parse_enum(text, binding.kind, binding.aliases)
        except ScpiParseError as exc:
            legal = ", ".join(binding.spec.enum_values)
            raise ValueError(
                f"{value!r} is not a valid {binding.kind.__name__}; "
                f"expected one of: {legal}"
            ) from exc

    def _enum_token(self, binding: _EnumBinding[E], value: object, method: str) -> str:
        try:
            member = self._member(binding, value)
        except ValueError as exc:
            raise ValueError(f"{method}: {exc}") from exc
        try:
            return binding.write_tokens[member]
        except KeyError:
            raise ValueError(f"{method}: {member!r} is not writable") from None

    # ------------------------------------------------------------------
    # SCPI helpers
    # ------------------------------------------------------------------
    async def _read_float(self, key: str, channel: int) -> float:
        self._validate_channel(channel)
        return await self._client().query_float(channel_query(key, channel))

    async def _read_int(self, key: str, channel: int) -> int:
        self._validate_channel(channel)
        return await self._client().query_int(channel_query(key, channel))

    async def _read_bool(self, key: str, channel: int) -> bool:
        self._validate_channel(channel)
        return await self._client().query_bool(channel_query(key, channel))

    async def _read_enum(self, binding: _EnumBinding[E], key: str, channel: int) -> E:
        self._validate_channel(channel)
        raw = await self._client().query(channel_query(key, channel))
        return parse_enum(raw, binding.kind, binding.aliases)

    async def _read_name(self, key: str, channel: int) -> str:
        self._validate_channel(channel)
        raw = await self._client().query(channel_query(key, channel))
        return unquote(split_csv(raw)[-1])

    async def _write_value(
        self, key: str, channel: int, value: str | bool | int | float
    ) -> None:
        self._validate_channel(channel)
        command = channel_write(key, channel, format_scpi(value))
        await self._client().write(command)

    async def _write_command(self, command: str) -> None:
        await self._client().write(command)

    async def _read_output_sync(self, channel: int) -> bool:
        self._validate_channel(channel)
        return await self._client().query_bool(_OUTPUT_SYNC_QUERY.format(n=channel))

    async def _optional(
        self, reader: Callable[..., Awaitable[T]], *args: object
    ) -> T | None:
        """Run one field read, degrading an unavailable field to ``None``."""
        try:
            return await reader(*args)
        except (UnsupportedCapabilityError, ScpiCommandError, ScpiParseError):
            return None

    # ------------------------------------------------------------------
    # System queries
    # ------------------------------------------------------------------
    async def identify(self) -> DeviceIdentity:
        raw = await self._client().query(system_command("idn"))
        fields = split_csv(raw)

        def field(index: int) -> str | None:
            if index >= len(fields):
                return None
            text = unquote(fields[index]).strip()
            return text or None

        return DeviceIdentity(
            vendor=field(0),
            model=field(1),
            serial=field(2),
            firmware=field(3),
            raw=raw,
        )

    async def read_system_info(self) -> SystemInfo:
        raw = await self._client().query(system_command("system_info"))
        fields = split_csv(raw)

        def field(index: int) -> str | None:
            if index >= len(fields):
                return None
            text = unquote(fields[index]).strip()
            return text or None

        return SystemInfo(
            build_date=field(0),
            firmware=field(1),
            hardware=field(2),
            device_type=field(3),
            family=field(4),
            max_frequency=field(5),
            reserved=",".join(fields[6:]) if len(fields) > 6 else None,
            raw=raw,
        )

    async def read_error(self) -> ScpiError:
        raw = await self._client().query(system_command("error"))
        return parse_scpi_error(raw)

    async def drain_errors(self) -> tuple[ScpiError, ...]:
        return await self._client().drain_errors()

    # ------------------------------------------------------------------
    # State snapshot
    # ------------------------------------------------------------------
    async def read_state(self, channel: int | None = None) -> GeneratorState:
        identity = await self.identify()
        system = await self._read_system_state()
        if channel is None:
            numbers = range(1, self.capabilities.channel_count + 1)
        else:
            self._validate_channel(channel)
            numbers = (channel,)
        channels: list[ChannelState] = []
        for number in numbers:
            channels.append(await self._read_channel_state(number))
        return GeneratorState(
            identity=identity, system=system, channels=tuple(channels)
        )

    async def _read_system_state(self) -> SystemState:
        return SystemState(
            language=await self._optional(self._read_system_string, "language"),
            beep_enabled=await self._optional(self._read_system_bool, "beep"),
            keys_locked=await self._optional(self._read_system_bool, "lock"),
            info=await self._optional(self.read_system_info),
        )

    async def _read_system_string(self, key: str) -> str:
        raw = await self._client().query(system_command(key))
        return unquote(raw)

    async def _read_system_bool(self, key: str) -> bool:
        raw = await self._client().query(system_command(key))
        return parse_bool(raw)

    async def _read_channel_state(self, channel: int) -> ChannelState:
        carrier = CarrierState(
            waveform=await self._optional(self.get_waveform, channel),
            frequency_hz=await self._optional(self.get_frequency_hz, channel),
            period_s=await self._optional(self.get_period_s, channel),
            amplitude=await self._optional(self.get_amplitude, channel),
            amplitude_unit=await self._optional(self.get_amplitude_unit, channel),
            offset_v=await self._optional(self.get_offset_v, channel),
            phase_deg=await self._optional(self.get_phase_deg, channel),
            high_level_v=await self._optional(self.get_high_level_v, channel),
            low_level_v=await self._optional(self.get_low_level_v, channel),
            duty_percent=await self._optional(self.get_duty_percent, channel),
            symmetry_percent=await self._optional(self.get_symmetry_percent, channel),
            arb_name=await self._optional(self._read_name, "arb_name", channel),
        )
        output = OutputState(
            enabled=await self._optional(self.get_output_enabled, channel),
            sync_enabled=await self._optional(self._read_output_sync, channel),
            load=await self._optional(self.get_load, channel),
            inverted=await self._optional(self.get_inverted, channel),
        )
        modulation = ModulationState(
            type=await self._optional(self.get_modulation_type, channel),
            source=await self._optional(self.get_modulation_source, channel),
            wave=await self._optional(self.get_modulation_wave, channel),
            frequency_hz=await self._optional(
                self.get_modulation_frequency_hz, channel
            ),
            depth_percent=await self._optional(
                self.get_modulation_depth_percent, channel
            ),
            arb_name=await self._optional(
                self._read_name, "modulation_arb_name", channel
            ),
            fsk_frequency_hz=await self._optional(self.get_fsk_frequency_hz, channel),
            psk_phase_deg=await self._optional(self.get_psk_phase_deg, channel),
            pwm_duty_percent=await self._optional(self.get_pwm_duty_percent, channel),
        )
        sweep = SweepState(
            type=await self._optional(self.get_sweep_type, channel),
            time_s=await self._optional(self.get_sweep_time_s, channel),
            start_hz=await self._optional(self.get_sweep_start_hz, channel),
            stop_hz=await self._optional(self.get_sweep_stop_hz, channel),
        )
        burst = BurstState(
            type=await self._optional(self.get_burst_type, channel),
            period_s=await self._optional(self.get_burst_period_s, channel),
            phase_deg=await self._optional(self.get_burst_phase_deg, channel),
            cycles=await self._optional(self.get_burst_cycles, channel),
        )
        harmonic = HarmonicState(
            type=await self._optional(self.get_harmonic_type, channel),
            order=await self._optional(self.get_harmonic_order, channel),
        )
        return ChannelState(
            channel=channel,
            mode=await self._optional(self.get_channel_mode, channel),
            carrier=carrier,
            output=output,
            modulation=modulation,
            sweep=sweep,
            burst=burst,
            harmonic=harmonic,
            arb_mode=await self._optional(self.get_arb_mode, channel),
            trigger_source=await self._optional(self.get_trigger_source, channel),
        )

    # ------------------------------------------------------------------
    # Carrier
    # ------------------------------------------------------------------
    async def get_waveform(self, channel: int) -> Waveform:
        self._require(self.supports_carrier, "get_waveform", "carrier.waveform")
        return await self._read_enum(_WAVEFORM_ENUM, "waveform", channel)

    async def set_waveform(self, channel: int, waveform: Waveform) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_carrier, "set_waveform", "carrier.waveform")
        token = self._enum_token(_WAVEFORM_ENUM, waveform, "set_waveform")
        await self._write_value("waveform", channel, token)

    async def get_frequency_hz(self, channel: int) -> float:
        self._require(self.supports_frequency, "get_frequency_hz", "carrier.frequency")
        return await self._read_float("frequency_hz", channel)

    async def set_frequency_hz(self, channel: int, hz: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_frequency, "set_frequency_hz", "carrier.frequency")
        value = self._number(
            "set_frequency_hz",
            hz,
            low=self.capabilities.carrier.frequency.sine_hz[0],
            high=self._max_frequency_hz(),
        )
        await self._write_value("frequency_hz", channel, value)

    async def get_period_s(self, channel: int) -> float:
        self._require(self.supports_period, "get_period_s", "carrier.period")
        return await self._read_float("period_s", channel)

    async def set_period_s(self, channel: int, seconds: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_period, "set_period_s", "carrier.period")
        period = self._number("set_period_s", seconds)
        if period <= 0:
            raise ValueError("set_period_s: period must be greater than zero")
        frequency = 1.0 / period
        self._number(
            "set_period_s",
            frequency,
            low=self.capabilities.carrier.frequency.sine_hz[0],
            high=self._max_frequency_hz(),
        )
        await self._write_value("frequency_hz", channel, frequency)

    async def get_amplitude(self, channel: int) -> float:
        self._require(self.supports_amplitude, "get_amplitude", "carrier.amplitude")
        return await self._read_float("amplitude", channel)

    async def set_amplitude(self, channel: int, value: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_amplitude, "set_amplitude", "carrier.amplitude")
        amplitude = self._number(
            "set_amplitude",
            value,
            low=self.capabilities.carrier.amplitude.min_value,
            high=self.capabilities.carrier.amplitude.max_value,
        )
        await self._write_value("amplitude", channel, amplitude)

    async def get_amplitude_unit(self, channel: int) -> AmplitudeUnit:
        self._require(
            self.supports_amplitude_unit,
            "get_amplitude_unit",
            "carrier.amplitude.unit",
        )
        return await self._read_enum(_AMPLITUDE_UNIT_ENUM, "amplitude_unit", channel)

    async def set_amplitude_unit(self, channel: int, unit: AmplitudeUnit) -> None:
        self._validate_channel(channel)
        self._require(
            self.can_set_amplitude_unit,
            "set_amplitude_unit",
            "carrier.amplitude.unit",
        )
        token = self._enum_token(_AMPLITUDE_UNIT_ENUM, unit, "set_amplitude_unit")
        await self._write_value("amplitude_unit", channel, token)

    async def get_offset_v(self, channel: int) -> float:
        self._require(self.supports_offset, "get_offset_v", "carrier.offset")
        return await self._read_float("offset_v", channel)

    async def set_offset_v(self, channel: int, volts: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_offset, "set_offset_v", "carrier.offset")
        offset = self._number(
            "set_offset_v",
            volts,
            low=self.capabilities.carrier.offset.min_v,
            high=self.capabilities.carrier.offset.max_v,
        )
        await self._write_value("offset_v", channel, offset)

    async def get_phase_deg(self, channel: int) -> float:
        self._require(self.supports_phase, "get_phase_deg", "carrier.phase")
        return await self._read_float("phase_deg", channel)

    async def set_phase_deg(self, channel: int, degrees: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_phase, "set_phase_deg", "carrier.phase")
        span = self.capabilities.carrier.phase_deg[1]
        phase = self._number("set_phase_deg", degrees, low=-span, high=span)
        await self._write_value("phase_deg", channel, phase)

    async def get_high_level_v(self, channel: int) -> float:
        self._require(self.supports_high_low, "get_high_level_v", "carrier.high_level")
        return await self._read_float("high_level_v", channel)

    async def set_high_level_v(self, channel: int, volts: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_high_low, "set_high_level_v", "carrier.high_level")
        level = self._number(
            "set_high_level_v", volts, low=-self._level_span(), high=self._level_span()
        )
        await self._write_value("high_level_v", channel, level)

    async def get_low_level_v(self, channel: int) -> float:
        self._require(self.supports_high_low, "get_low_level_v", "carrier.low_level")
        return await self._read_float("low_level_v", channel)

    async def set_low_level_v(self, channel: int, volts: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_high_low, "set_low_level_v", "carrier.low_level")
        level = self._number(
            "set_low_level_v", volts, low=-self._level_span(), high=self._level_span()
        )
        await self._write_value("low_level_v", channel, level)

    def _level_span(self) -> float:
        carrier = self.capabilities.carrier
        return carrier.amplitude.max_value + carrier.offset.max_v

    async def get_duty_percent(self, channel: int) -> float:
        self._require(self.supports_duty, "get_duty_percent", "carrier.duty")
        return await self._read_float("duty_percent", channel)

    async def set_duty_percent(self, channel: int, percent: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_duty, "set_duty_percent", "carrier.duty")
        value = self._number(
            "set_duty_percent",
            percent,
            low=self.capabilities.carrier.duty_percent[0],
            high=self.capabilities.carrier.duty_percent[1],
        )
        await self._write_value("duty_percent", channel, value)

    async def get_symmetry_percent(self, channel: int) -> float:
        self._require(
            self.supports_symmetry, "get_symmetry_percent", "carrier.symmetry"
        )
        return await self._read_float("symmetry_percent", channel)

    async def set_symmetry_percent(self, channel: int, percent: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_symmetry, "set_symmetry_percent", "carrier.symmetry")
        value = self._number(
            "set_symmetry_percent",
            percent,
            low=self.capabilities.carrier.symmetry_percent[0],
            high=self.capabilities.carrier.symmetry_percent[1],
        )
        await self._write_value("symmetry_percent", channel, value)

    # ------------------------------------------------------------------
    # Output
    # ------------------------------------------------------------------
    async def get_output_enabled(self, channel: int) -> bool:
        self._require(self.supports_output, "get_output_enabled", "output.enabled")
        return await self._read_bool("output_enabled", channel)

    async def set_output_enabled(self, channel: int, enabled: bool) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_output, "set_output_enabled", "output.enabled")
        await self._write_value(
            "output_enabled", channel, self._boolean("set_output_enabled", enabled)
        )

    async def get_output_sync(self) -> bool:
        self._require(self.supports_sync, "get_output_sync", "output.sync")
        return await self._read_output_sync(1)

    async def set_output_sync(self, enabled: bool) -> None:
        self._require(self.can_set_sync, "set_output_sync", "output.sync")
        value = self._boolean("set_output_sync", enabled)
        await self._write_command(
            _OUTPUT_SYNC_WRITE.format(n=1, value=format_scpi(value))
        )

    async def get_load(self, channel: int) -> OutputLoad:
        self._require(self.supports_load, "get_load", "output.load")
        ohms = await self._read_float("load_ohm", channel)
        return OutputLoad(mode=LoadMode.OHMS, ohms=ohms)

    async def set_load_ohm(self, channel: int, ohms: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_load, "set_load_ohm", "output.load")
        load = self._number(
            "set_load_ohm",
            ohms,
            low=self.capabilities.output.load.min_ohm,
            high=self.capabilities.output.load.max_ohm,
        )
        await self._write_value("load_ohm", channel, load)

    async def set_load_high_z(self, channel: int) -> None:
        self._validate_channel(channel)
        raise self._unsupported("set_load_high_z", "output.load.high_z")

    async def get_inverted(self, channel: int) -> bool:
        self._require(self.supports_invert, "get_inverted", "output.invert")
        return await self._read_bool("inverted", channel)

    async def set_inverted(self, channel: int, inverted: bool) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_invert, "set_inverted", "output.invert")
        await self._write_value(
            "inverted", channel, self._boolean("set_inverted", inverted)
        )

    async def get_channel_mode(self, channel: int) -> ChannelMode:
        self._require(self.supports_carrier, "get_channel_mode", "channel.mode")
        return await self._read_enum(_CHANNEL_MODE_ENUM, "mode", channel)

    # ------------------------------------------------------------------
    # Modulation
    # ------------------------------------------------------------------
    async def get_modulation_type(self, channel: int) -> ModulationType:
        self._require(
            self.supports_modulation, "get_modulation_type", "modulation.type"
        )
        return await self._read_enum(_MODULATION_TYPE_ENUM, "mod_type", channel)

    async def set_modulation_type(self, channel: int, kind: ModulationType) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_modulation, "set_modulation_type", "modulation.type")
        token = self._enum_token(_MODULATION_TYPE_ENUM, kind, "set_modulation_type")
        await self._write_value("mod_type", channel, token)

    async def get_modulation_source(self, channel: int) -> ModulationSource:
        self._require(
            self.supports_modulation, "get_modulation_source", "modulation.source"
        )
        return await self._read_enum(_MODULATION_SOURCE_ENUM, "mod_source", channel)

    async def set_modulation_source(
        self, channel: int, source: ModulationSource
    ) -> None:
        self._validate_channel(channel)
        self._require(
            self.can_set_modulation, "set_modulation_source", "modulation.source"
        )
        token = self._enum_token(
            _MODULATION_SOURCE_ENUM, source, "set_modulation_source"
        )
        await self._write_value("mod_source", channel, token)

    async def get_modulation_wave(self, channel: int) -> ModulationWave:
        self._require(
            self.supports_modulation, "get_modulation_wave", "modulation.wave"
        )
        return await self._read_enum(_MODULATION_WAVE_ENUM, "mod_wave", channel)

    async def set_modulation_wave(self, channel: int, wave: ModulationWave) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_modulation, "set_modulation_wave", "modulation.wave")
        token = self._enum_token(_MODULATION_WAVE_ENUM, wave, "set_modulation_wave")
        await self._write_value("mod_wave", channel, token)

    async def get_modulation_frequency_hz(self, channel: int) -> float:
        self._require(
            self.supports_modulation,
            "get_modulation_frequency_hz",
            "modulation.frequency",
        )
        return await self._read_float("mod_frequency_hz", channel)

    async def set_modulation_frequency_hz(self, channel: int, hz: float) -> None:
        self._validate_channel(channel)
        self._require(
            self.can_set_modulation,
            "set_modulation_frequency_hz",
            "modulation.frequency",
        )
        value = self._number(
            "set_modulation_frequency_hz",
            hz,
            low=self.capabilities.modulation.frequency_hz[0],
            high=self.capabilities.modulation.frequency_hz[1],
        )
        await self._write_value("mod_frequency_hz", channel, value)

    async def get_modulation_depth_percent(self, channel: int) -> float:
        self._require(
            self.supports_modulation,
            "get_modulation_depth_percent",
            "modulation.depth",
        )
        return await self._read_float("mod_depth_percent", channel)

    async def set_modulation_depth_percent(self, channel: int, percent: float) -> None:
        self._validate_channel(channel)
        self._require(
            self.can_set_modulation,
            "set_modulation_depth_percent",
            "modulation.depth",
        )
        value = self._number(
            "set_modulation_depth_percent",
            percent,
            low=self.capabilities.modulation.depth_percent[0],
            high=self.capabilities.modulation.depth_percent[1],
        )
        await self._write_value("mod_depth_percent", channel, value)

    async def get_modulation_arb_name(self, channel: int) -> str:
        self._require(
            self.supports_modulation, "get_modulation_arb_name", "modulation.arb"
        )
        return await self._read_name("modulation_arb_name", channel)

    async def get_fsk_frequency_hz(self, channel: int) -> float:
        self._require(self.supports_fsk, "get_fsk_frequency_hz", "modulation.fsk")
        return await self._read_float("fsk_frequency_hz", channel)

    async def set_fsk_frequency_hz(self, channel: int, hz: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_fsk, "set_fsk_frequency_hz", "modulation.fsk")
        value = self._number(
            "set_fsk_frequency_hz",
            hz,
            low=self.capabilities.carrier.frequency.sine_hz[0],
            high=self._max_frequency_hz(),
        )
        await self._write_value("fsk_frequency_hz", channel, value)

    async def get_psk_phase_deg(self, channel: int) -> float:
        self._require(self.supports_psk, "get_psk_phase_deg", "modulation.psk")
        return await self._read_float("psk_phase_deg", channel)

    async def set_psk_phase_deg(self, channel: int, degrees: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_psk, "set_psk_phase_deg", "modulation.psk")
        span = self.capabilities.carrier.phase_deg[1]
        value = self._number("set_psk_phase_deg", degrees, low=-span, high=span)
        await self._write_value("psk_phase_deg", channel, value)

    async def get_pwm_duty_percent(self, channel: int) -> float:
        self._require(self.supports_pwm, "get_pwm_duty_percent", "modulation.pwm")
        return await self._read_float("pwm_duty_percent", channel)

    async def set_pwm_duty_percent(self, channel: int, percent: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_pwm, "set_pwm_duty_percent", "modulation.pwm")
        value = self._number("set_pwm_duty_percent", percent, low=0.0, high=100.0)
        await self._write_value("pwm_duty_percent", channel, value)

    # ------------------------------------------------------------------
    # Sweep
    # ------------------------------------------------------------------
    async def get_sweep_type(self, channel: int) -> SweepType:
        self._require(self.supports_sweep, "get_sweep_type", "sweep.type")
        return await self._read_enum(_SWEEP_TYPE_ENUM, "sweep_type", channel)

    async def set_sweep_type(self, channel: int, kind: SweepType) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_sweep, "set_sweep_type", "sweep.type")
        token = self._enum_token(_SWEEP_TYPE_ENUM, kind, "set_sweep_type")
        await self._write_value("sweep_type", channel, token)

    async def get_sweep_time_s(self, channel: int) -> float:
        self._require(self.supports_sweep, "get_sweep_time_s", "sweep.time")
        return await self._read_float("sweep_time_s", channel)

    async def set_sweep_time_s(self, channel: int, seconds: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_sweep, "set_sweep_time_s", "sweep.time")
        value = self._number(
            "set_sweep_time_s",
            seconds,
            low=self.capabilities.sweep.time_s[0],
            high=self.capabilities.sweep.time_s[1],
        )
        await self._write_value("sweep_time_s", channel, value)

    async def get_sweep_start_hz(self, channel: int) -> float:
        self._require(self.supports_sweep, "get_sweep_start_hz", "sweep.start")
        return await self._read_float("sweep_start_hz", channel)

    async def set_sweep_start_hz(self, channel: int, hz: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_sweep, "set_sweep_start_hz", "sweep.start")
        value = self._number(
            "set_sweep_start_hz", hz, low=0.0, high=self._max_frequency_hz()
        )
        await self._write_value("sweep_start_hz", channel, value)

    async def get_sweep_stop_hz(self, channel: int) -> float:
        self._require(self.supports_sweep, "get_sweep_stop_hz", "sweep.stop")
        return await self._read_float("sweep_stop_hz", channel)

    async def set_sweep_stop_hz(self, channel: int, hz: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_sweep, "set_sweep_stop_hz", "sweep.stop")
        value = self._number(
            "set_sweep_stop_hz", hz, low=0.0, high=self._max_frequency_hz()
        )
        await self._write_value("sweep_stop_hz", channel, value)

    # ------------------------------------------------------------------
    # Burst
    # ------------------------------------------------------------------
    async def get_burst_type(self, channel: int) -> BurstType:
        self._require(self.supports_burst, "get_burst_type", "burst.type")
        return await self._read_enum(_BURST_TYPE_ENUM, "burst_type", channel)

    async def set_burst_type(self, channel: int, kind: BurstType) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_burst, "set_burst_type", "burst.type")
        token = self._enum_token(_BURST_TYPE_ENUM, kind, "set_burst_type")
        await self._write_value("burst_type", channel, token)

    async def get_burst_period_s(self, channel: int) -> float:
        self._require(self.supports_burst, "get_burst_period_s", "burst.period")
        return await self._read_float("burst_period_s", channel)

    async def set_burst_period_s(self, channel: int, seconds: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_burst, "set_burst_period_s", "burst.period")
        value = self._number(
            "set_burst_period_s",
            seconds,
            low=self.capabilities.burst.period_s[0],
            high=self.capabilities.burst.period_s[1],
        )
        await self._write_value("burst_period_s", channel, value)

    async def get_burst_phase_deg(self, channel: int) -> float:
        self._require(self.supports_burst, "get_burst_phase_deg", "burst.phase")
        return await self._read_float("burst_phase_deg", channel)

    async def set_burst_phase_deg(self, channel: int, degrees: float) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_burst, "set_burst_phase_deg", "burst.phase")
        value = self._number(
            "set_burst_phase_deg",
            degrees,
            low=self.capabilities.burst.phase_deg[0],
            high=self.capabilities.burst.phase_deg[1],
        )
        await self._write_value("burst_phase_deg", channel, value)

    async def get_burst_cycles(self, channel: int) -> int:
        self._require(self.supports_burst, "get_burst_cycles", "burst.cycles")
        return await self._read_int("burst_cycles", channel)

    async def set_burst_cycles(self, channel: int, cycles: int) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_burst, "set_burst_cycles", "burst.cycles")
        value = self._integer(
            "set_burst_cycles",
            cycles,
            low=self.capabilities.burst.cycles[0],
            high=self.capabilities.burst.cycles[1],
        )
        await self._write_value("burst_cycles", channel, value)

    # ------------------------------------------------------------------
    # Harmonic
    # ------------------------------------------------------------------
    async def get_harmonic_type(self, channel: int) -> HarmonicType:
        self._require(self.supports_harmonic, "get_harmonic_type", "harmonic.type")
        return await self._read_enum(_HARMONIC_TYPE_ENUM, "harmonic_type", channel)

    async def set_harmonic_type(self, channel: int, kind: HarmonicType) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_harmonic, "set_harmonic_type", "harmonic.type")
        token = self._enum_token(_HARMONIC_TYPE_ENUM, kind, "set_harmonic_type")
        await self._write_value("harmonic_type", channel, token)

    async def get_harmonic_order(self, channel: int) -> int:
        self._require(self.supports_harmonic, "get_harmonic_order", "harmonic.order")
        return await self._read_int("harmonic_order", channel)

    async def set_harmonic_order(self, channel: int, order: int) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_harmonic, "set_harmonic_order", "harmonic.order")
        value = self._integer(
            "set_harmonic_order",
            order,
            low=self.capabilities.harmonic.orders[0],
            high=self.capabilities.harmonic.orders[1],
        )
        await self._write_value("harmonic_order", channel, value)

    # ------------------------------------------------------------------
    # Arbitrary and trigger
    # ------------------------------------------------------------------
    async def get_arb_mode(self, channel: int) -> ArbMode:
        self._require(self.supports_arb, "get_arb_mode", "arb.mode")
        return await self._read_enum(_ARB_MODE_ENUM, "arb_mode", channel)

    async def set_arb_mode(self, channel: int, mode: ArbMode) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_arb, "set_arb_mode", "arb.mode")
        token = self._enum_token(_ARB_MODE_ENUM, mode, "set_arb_mode")
        await self._write_value("arb_mode", channel, token)

    async def get_trigger_source(self, channel: int) -> TriggerSource:
        self._require(self.supports_trigger, "get_trigger_source", "trigger.source")
        return await self._read_enum(_TRIGGER_SOURCE_ENUM, "trigger_source", channel)

    async def set_trigger_source(self, channel: int, source: TriggerSource) -> None:
        self._validate_channel(channel)
        self._require(self.can_set_trigger, "set_trigger_source", "trigger.source")
        token = self._enum_token(_TRIGGER_SOURCE_ENUM, source, "set_trigger_source")
        await self._write_value("trigger_source", channel, token)

    async def upload_arb(
        self, channel: int, name: str, samples: Sequence[float]
    ) -> None:
        self._validate_channel(channel)
        raise self._unsupported("upload_arb", "arb.upload")


class UTG4162A(UTG4000AFamily):
    """The bench unit: 160 MHz, two channels, the full family feature set."""

    capabilities: ClassVar[SignalGeneratorCapabilities] = UTG4162A_CAPABILITIES
    label: str = "unit_technologies.utg4000a.UTG4162A"
    display_name: str = "Uni-T UTG4162A"
