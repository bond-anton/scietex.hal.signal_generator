"""Columnar SCPI command map for the Uni-T UTG4000A family.

Every template uses ``{n}`` for the 1-based channel and ``{value}`` for the
argument, so the driver formats one shape only. The ``verified_read`` flag is
true for every query confirmed on the bench unit; ``verified_write`` is true
only for the eleven setters whose idempotent writes were proven live.

The table is the documented dialect. The driver deviates from two entries where
the bench unit disagrees with the manual; those deviations live in
``driver.py`` and are called out there.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from ...base.capabilities import (
    AmplitudeUnit,
    ArbMode,
    BurstType,
    ChannelMode,
    HarmonicType,
    ModulationSource,
    ModulationType,
    ModulationWave,
    SweepType,
    TriggerSource,
    Waveform,
)

__all__ = [
    "AMPLITUDE_UNIT_ALIASES",
    "AMPLITUDE_UNIT_WRITE_TOKENS",
    "ARB_MODE_ALIASES",
    "ARB_MODE_WRITE_TOKENS",
    "BURST_TYPE_ALIASES",
    "BURST_TYPE_WRITE_TOKENS",
    "CHANNEL_COMMANDS",
    "CHANNEL_MODE_ALIASES",
    "CommandSpec",
    "HARMONIC_TYPE_ALIASES",
    "HARMONIC_TYPE_WRITE_TOKENS",
    "MODULATION_SOURCE_ALIASES",
    "MODULATION_SOURCE_WRITE_TOKENS",
    "MODULATION_TYPE_ALIASES",
    "MODULATION_TYPE_WRITE_TOKENS",
    "MODULATION_WAVE_ALIASES",
    "MODULATION_WAVE_WRITE_TOKENS",
    "SWEEP_TYPE_ALIASES",
    "SWEEP_TYPE_WRITE_TOKENS",
    "SYSTEM_COMMANDS",
    "TRIGGER_SOURCE_ALIASES",
    "TRIGGER_SOURCE_WRITE_TOKENS",
    "WAVEFORM_ALIASES",
    "WAVEFORM_WRITE_TOKENS",
    "channel_query",
    "channel_write",
    "system_command",
]

ValueKind = Literal["float", "int", "bool", "enum", "string"]


@dataclass(frozen=True, slots=True)
class CommandSpec:
    """One logical setting and the SCPI strings that read and write it."""

    key: str
    query: str
    write: str | None = None
    value_kind: ValueKind = "string"
    enum_values: tuple[str, ...] = ()
    verified_read: bool = False
    verified_write: bool = False
    note: str = ""


def _spec(  # noqa: PLR0913 - table builder; keyword-only flags keep 45 call sites readable
    key: str,
    query: str,
    write: str | None = None,
    *,
    kind: ValueKind = "string",
    enums: tuple[str, ...] = (),
    verified_write: bool = False,
    note: str = "",
) -> CommandSpec:
    return CommandSpec(
        key=key,
        query=query,
        write=write,
        value_kind=kind,
        enum_values=enums,
        verified_read=True,
        verified_write=verified_write,
        note=note,
    )


_WAVE_ENUMS = ("SINe", "SQUare", "RAMP", "PULSe", "NOISe", "DC", "ARB", "HARMonic")
_MOD_TYPE_ENUMS = (
    "AM",
    "FM",
    "PM",
    "ASK",
    "FSK",
    "PSK",
    "BPSK",
    "QPSK",
    "OSK",
    "QAM",
    "PWM",
    "SUM",
)

CHANNEL_COMMANDS: dict[str, CommandSpec] = {
    "waveform": _spec(
        "waveform",
        ":CHANnel{n}:BASE:WAVE?",
        ":CHANnel{n}:BASE:WAVE {value}",
        kind="enum",
        enums=_WAVE_ENUMS,
        verified_write=True,
    ),
    "frequency_hz": _spec(
        "frequency_hz",
        ":CHANnel{n}:BASE:FREQuency?",
        ":CHANnel{n}:BASE:FREQuency {value}",
        kind="float",
        verified_write=True,
        note="Hz; the carrier lives under BASE, never SOURce",
    ),
    "period_s": _spec(
        "period_s",
        ":CHANnel{n}:BASE:PERiod?",
        kind="float",
        note="read-only; set_period_s writes the reciprocal frequency",
    ),
    "amplitude": _spec(
        "amplitude",
        ":CHANnel{n}:BASE:AMPLitude?",
        ":CHANnel{n}:BASE:AMPLitude {value}",
        kind="float",
        verified_write=True,
        note="value in the active amplitude unit",
    ),
    "amplitude_unit": _spec(
        "amplitude_unit",
        ":CHANnel{n}:AMPLitude:UNIT?",
        ":CHANnel{n}:AMPLitude:UNIT {value}",
        kind="enum",
        enums=("VPP", "VRMS", "DBM"),
    ),
    "offset_v": _spec(
        "offset_v",
        ":CHANnel{n}:BASE:OFFSet?",
        ":CHANnel{n}:BASE:OFFSet {value}",
        kind="float",
        verified_write=True,
    ),
    "phase_deg": _spec(
        "phase_deg",
        ":CHANnel{n}:BASE:PHASe?",
        ":CHANnel{n}:BASE:PHASe {value}",
        kind="float",
        verified_write=True,
    ),
    "high_level_v": _spec(
        "high_level_v",
        ":CHANnel{n}:BASE:HIGH?",
        ":CHANnel{n}:BASE:HIGH {value}",
        kind="float",
    ),
    "low_level_v": _spec(
        "low_level_v",
        ":CHANnel{n}:BASE:LOW?",
        ":CHANnel{n}:BASE:LOW {value}",
        kind="float",
    ),
    "duty_percent": _spec(
        "duty_percent",
        ":CHANnel{n}:BASE:DUTY?",
        ":CHANnel{n}:BASE:DUTY {value}",
        kind="float",
        verified_write=True,
    ),
    "symmetry_percent": _spec(
        "symmetry_percent",
        ":CHANnel{n}:RAMP:SYMMetry?",
        ":CHANnel{n}:RAMP:SYMMetry {value}",
        kind="float",
    ),
    "arb_name": _spec(
        "arb_name",
        ":CHANnel{n}:BASE:ARB?",
        kind="string",
        note='returns INTernal,"<file>.bsv"',
    ),
    "output_enabled": _spec(
        "output_enabled",
        ":CHANnel{n}:OUTPut?",
        ":CHANnel{n}:OUTPut {value}",
        kind="bool",
        verified_write=True,
    ),
    "output_sync": _spec(
        "output_sync",
        ":CHANnel{n}:OUTPut:SYNC?",
        ":CHANnel{n}:OUTPut:SYNC {value}",
        kind="bool",
        verified_write=True,
        note="the documented global :OUTPut:SYNC is rejected (-113)",
    ),
    "load_ohm": _spec(
        "load_ohm",
        ":CHANnel{n}:LOAD?",
        ":CHANnel{n}:LOAD {value}",
        kind="float",
        verified_write=True,
    ),
    "inverted": _spec(
        "inverted",
        ":CHANnel{n}:INV?",
        ":CHANnel{n}:INV {value}",
        kind="bool",
    ),
    "mode": _spec(
        "mode",
        ":CHANnel{n}:MODE?",
        kind="enum",
        enums=("CONTinue",),
        note="read-only: CONTinue / MODulation / SWEep / BURSt",
    ),
    "mod_type": _spec(
        "mod_type",
        ":CHANnel{n}:MOD:TYPE?",
        ":CHANnel{n}:MOD:TYPE {value}",
        kind="enum",
        enums=_MOD_TYPE_ENUMS,
        verified_write=True,
    ),
    "mod_source": _spec(
        "mod_source",
        ":CHANnel{n}:MOD:SOURce?",
        ":CHANnel{n}:MOD:SOURce {value}",
        kind="enum",
        enums=("INTernal", "EXTernal"),
    ),
    "mod_wave": _spec(
        "mod_wave",
        ":CHANnel{n}:MOD:WAVE?",
        ":CHANnel{n}:MOD:WAVE {value}",
        kind="enum",
        enums=("SINe", "SQUare", "RAMP", "NOISe", "ARB"),
        note="UPRamp/DNRamp are the live-accepted ramp tokens",
    ),
    "mod_frequency_hz": _spec(
        "mod_frequency_hz",
        ":CHANnel{n}:MOD:FREQuency?",
        ":CHANnel{n}:MOD:FREQuency {value}",
        kind="float",
    ),
    "mod_depth_percent": _spec(
        "mod_depth_percent",
        ":CHANnel{n}:MOD:DEPTh?",
        ":CHANnel{n}:MOD:DEPTh {value}",
        kind="float",
    ),
    "modulation_arb_name": _spec(
        "modulation_arb_name",
        ":CHANnel{n}:MOD:ARB?",
        kind="string",
        note='returns INTernal,"<file>.bsv"',
    ),
    "fsk_frequency_hz": _spec(
        "fsk_frequency_hz",
        ":CHANnel{n}:FSK:FREQuency?",
        ":CHANnel{n}:FSK:FREQuency {value}",
        kind="float",
    ),
    "psk_phase_deg": _spec(
        "psk_phase_deg",
        ":CHANnel{n}:PSK:PHASe?",
        ":CHANnel{n}:PSK:PHASe {value}",
        kind="float",
    ),
    "pwm_duty_percent": _spec(
        "pwm_duty_percent",
        ":CHANnel{n}:PWM:DUTY?",
        ":CHANnel{n}:PWM:DUTY {value}",
        kind="float",
    ),
    "sweep_type": _spec(
        "sweep_type",
        ":CHANnel{n}:SWEep:TYPE?",
        ":CHANnel{n}:SWEep:TYPE {value}",
        kind="enum",
        enums=("LINe", "LOG"),
        verified_write=True,
    ),
    "sweep_time_s": _spec(
        "sweep_time_s",
        ":CHANnel{n}:SWEep:TIME?",
        ":CHANnel{n}:SWEep:TIME {value}",
        kind="float",
    ),
    "sweep_start_hz": _spec(
        "sweep_start_hz",
        ":CHANnel{n}:SWEep:FREQuency:STARt?",
        ":CHANnel{n}:SWEep:FREQuency:STARt {value}",
        kind="float",
        note="the bare :SWEep:STARt leaf is rejected by the bench unit",
    ),
    "sweep_stop_hz": _spec(
        "sweep_stop_hz",
        ":CHANnel{n}:SWEep:FREQuency:STOP?",
        ":CHANnel{n}:SWEep:FREQuency:STOP {value}",
        kind="float",
    ),
    "burst_type": _spec(
        "burst_type",
        ":CHANnel{n}:BURSt:TYPE?",
        ":CHANnel{n}:BURSt:TYPE {value}",
        kind="enum",
        enums=("NCYC", "INF", "GATE"),
    ),
    "burst_period_s": _spec(
        "burst_period_s",
        ":CHANnel{n}:BURSt:PERiod?",
        ":CHANnel{n}:BURSt:PERiod {value}",
        kind="float",
    ),
    "burst_phase_deg": _spec(
        "burst_phase_deg",
        ":CHANnel{n}:BURSt:PHASe?",
        ":CHANnel{n}:BURSt:PHASe {value}",
        kind="float",
    ),
    "burst_cycles": _spec(
        "burst_cycles",
        ":CHANnel{n}:BURSt:CYCles?",
        ":CHANnel{n}:BURSt:CYCles {value}",
        kind="int",
    ),
    "harmonic_type": _spec(
        "harmonic_type",
        ":CHANnel{n}:HARMonic:TYPE?",
        ":CHANnel{n}:HARMonic:TYPE {value}",
        kind="enum",
        enums=("ODD", "EVEN", "ALL", "USER"),
    ),
    "harmonic_order": _spec(
        "harmonic_order",
        ":CHANnel{n}:HARMonic:ORDER?",
        ":CHANnel{n}:HARMonic:ORDER {value}",
        kind="int",
    ),
    "arb_mode": _spec(
        "arb_mode",
        ":CHANnel{n}:ARB:MODE?",
        ":CHANnel{n}:ARB:MODE {value}",
        kind="enum",
        enums=("DDS",),
    ),
    "trigger_source": _spec(
        "trigger_source",
        ":CHANnel{n}:TRIGger:SOURce?",
        ":CHANnel{n}:TRIGger:SOURce {value}",
        kind="enum",
        enums=("INTernal", "EXTernal", "MANual"),
    ),
}

SYSTEM_COMMANDS: dict[str, CommandSpec] = {
    "idn": _spec("idn", "*IDN?", kind="string"),
    "idn_uci": _spec("idn_uci", ":IDN?", kind="string"),
    "system_info": _spec("system_info", ":SYSTem:INFO?", kind="string"),
    "language": _spec(
        "language",
        ":SYSTem:LANG?",
        ":SYSTem:LANG {value}",
        kind="string",
    ),
    "beep": _spec(
        "beep",
        ":SYSTem:BEEP?",
        ":SYSTem:BEEP {value}",
        kind="bool",
    ),
    "lock": _spec(
        "lock",
        ":SYSTem:LOCK?",
        ":SYSTem:LOCK {value}",
        kind="bool",
    ),
    "error": _spec("error", ":SYSTem:ERR?", kind="string"),
}


def _validate_channel(n: object) -> int:
    if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= 2:
        raise ValueError(f"channel must be an integer in 1..2, got {n!r}")
    return n


def channel_query(key: str, n: int) -> str:
    """Render the query for ``key`` on channel ``n``."""
    spec = CHANNEL_COMMANDS[key]
    return spec.query.format(n=_validate_channel(n))


def channel_write(key: str, n: int, value: str) -> str:
    """Render the write for ``key`` on channel ``n``.

    Raises:
        ValueError: the setting is read-only or ``n`` is not a valid channel.
        KeyError: ``key`` is not in :data:`CHANNEL_COMMANDS`.
    """
    spec = CHANNEL_COMMANDS[key]
    if spec.write is None:
        raise ValueError(f"{key!r} is read-only")
    return spec.write.format(n=_validate_channel(n), value=value)


def system_command(key: str) -> str:
    """Render the query for a system-level ``key``."""
    return SYSTEM_COMMANDS[key].query


# Read spellings reported by the device; keys are upper-cased by parse_enum.
WAVEFORM_ALIASES: dict[str, Waveform] = {
    "SIN": Waveform.SINE,
    "SINE": Waveform.SINE,
    "SQU": Waveform.SQUARE,
    "SQUARE": Waveform.SQUARE,
    "RAMP": Waveform.RAMP,
    "TRI": Waveform.RAMP,
    "TRIANGLE": Waveform.RAMP,
    "PULS": Waveform.PULSE,
    "PULSE": Waveform.PULSE,
    "NOIS": Waveform.NOISE,
    "NOISE": Waveform.NOISE,
    "DC": Waveform.DC,
    "ARB": Waveform.ARB,
    "ARBITRARY": Waveform.ARB,
    "HARM": Waveform.HARMONIC,
    "HARMONIC": Waveform.HARMONIC,
}

WAVEFORM_WRITE_TOKENS: dict[Waveform, str] = {
    Waveform.SINE: "SINe",
    Waveform.SQUARE: "SQUare",
    Waveform.RAMP: "RAMP",
    Waveform.PULSE: "PULSe",
    Waveform.NOISE: "NOISe",
    Waveform.DC: "DC",
    Waveform.ARB: "ARB",
    Waveform.HARMONIC: "HARMonic",
}

MODULATION_TYPE_ALIASES: dict[str, ModulationType] = {
    member.name: member for member in ModulationType
}
MODULATION_TYPE_WRITE_TOKENS: dict[ModulationType, str] = {
    member: member.name for member in ModulationType
}

MODULATION_SOURCE_ALIASES: dict[str, ModulationSource] = {
    "INT": ModulationSource.INTERNAL,
    "INTERNAL": ModulationSource.INTERNAL,
    "EXT": ModulationSource.EXTERNAL,
    "EXTERNAL": ModulationSource.EXTERNAL,
}
MODULATION_SOURCE_WRITE_TOKENS: dict[ModulationSource, str] = {
    ModulationSource.INTERNAL: "INTernal",
    ModulationSource.EXTERNAL: "EXTernal",
}

MODULATION_WAVE_ALIASES: dict[str, ModulationWave] = {
    "SIN": ModulationWave.SINE,
    "SINE": ModulationWave.SINE,
    "SQU": ModulationWave.SQUARE,
    "SQUARE": ModulationWave.SQUARE,
    "UPR": ModulationWave.RAMP_UP,
    "UPRAMP": ModulationWave.RAMP_UP,
    "RAMPUP": ModulationWave.RAMP_UP,
    "RAMP_UP": ModulationWave.RAMP_UP,
    "DNR": ModulationWave.RAMP_DOWN,
    "DNRAMP": ModulationWave.RAMP_DOWN,
    "RAMPDOWN": ModulationWave.RAMP_DOWN,
    "RAMP_DOWN": ModulationWave.RAMP_DOWN,
    "NOIS": ModulationWave.NOISE,
    "NOISE": ModulationWave.NOISE,
    "ARB": ModulationWave.ARB,
}
MODULATION_WAVE_WRITE_TOKENS: dict[ModulationWave, str] = {
    ModulationWave.SINE: "SINe",
    ModulationWave.SQUARE: "SQUare",
    ModulationWave.RAMP_UP: "UPRamp",
    ModulationWave.RAMP_DOWN: "DNRamp",
    ModulationWave.NOISE: "NOISe",
    ModulationWave.ARB: "ARB",
}

SWEEP_TYPE_ALIASES: dict[str, SweepType] = {
    "LIN": SweepType.LINEAR,
    "LINE": SweepType.LINEAR,
    "LINEAR": SweepType.LINEAR,
    "LOG": SweepType.LOGARITHMIC,
    "LOGARITHMIC": SweepType.LOGARITHMIC,
}
SWEEP_TYPE_WRITE_TOKENS: dict[SweepType, str] = {
    SweepType.LINEAR: "LINe",
    SweepType.LOGARITHMIC: "LOG",
}

BURST_TYPE_ALIASES: dict[str, BurstType] = {
    "NCYC": BurstType.N_CYCLE,
    "N-CYCLE": BurstType.N_CYCLE,
    "N_CYCLE": BurstType.N_CYCLE,
    "INF": BurstType.INFINITE,
    "INFINITE": BurstType.INFINITE,
    "GATE": BurstType.GATE,
}
BURST_TYPE_WRITE_TOKENS: dict[BurstType, str] = {
    BurstType.N_CYCLE: "NCYC",
    BurstType.INFINITE: "INF",
    BurstType.GATE: "GATE",
}

HARMONIC_TYPE_ALIASES: dict[str, HarmonicType] = {
    member.name: member for member in HarmonicType
}
HARMONIC_TYPE_WRITE_TOKENS: dict[HarmonicType, str] = {
    member: member.name for member in HarmonicType
}

TRIGGER_SOURCE_ALIASES: dict[str, TriggerSource] = {
    "INT": TriggerSource.INTERNAL,
    "INTERNAL": TriggerSource.INTERNAL,
    "EXT": TriggerSource.EXTERNAL,
    "EXTERNAL": TriggerSource.EXTERNAL,
    "MAN": TriggerSource.MANUAL,
    "MANUAL": TriggerSource.MANUAL,
}
TRIGGER_SOURCE_WRITE_TOKENS: dict[TriggerSource, str] = {
    TriggerSource.INTERNAL: "INTernal",
    TriggerSource.EXTERNAL: "EXTernal",
    TriggerSource.MANUAL: "MANual",
}

AMPLITUDE_UNIT_ALIASES: dict[str, AmplitudeUnit] = {
    "VPP": AmplitudeUnit.VPP,
    "V": AmplitudeUnit.VPP,
    "VRMS": AmplitudeUnit.VRMS,
    "DBM": AmplitudeUnit.DBM,
}
AMPLITUDE_UNIT_WRITE_TOKENS: dict[AmplitudeUnit, str] = {
    AmplitudeUnit.VPP: "VPP",
    AmplitudeUnit.VRMS: "VRMS",
    AmplitudeUnit.DBM: "DBM",
}

CHANNEL_MODE_ALIASES: dict[str, ChannelMode] = {
    "CONT": ChannelMode.CONTINUOUS,
    "CONTINUE": ChannelMode.CONTINUOUS,
    "CONTINUOUS": ChannelMode.CONTINUOUS,
    "MOD": ChannelMode.MODULATION,
    "MODULATION": ChannelMode.MODULATION,
    "SWE": ChannelMode.SWEEP,
    "SWEEP": ChannelMode.SWEEP,
    "BURS": ChannelMode.BURST,
    "BURST": ChannelMode.BURST,
}

ARB_MODE_ALIASES: dict[str, ArbMode] = {member.name: member for member in ArbMode}
ARB_MODE_WRITE_TOKENS: dict[ArbMode, str] = {member: member.name for member in ArbMode}
