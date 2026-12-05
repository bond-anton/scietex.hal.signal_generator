"""Tests for the UTG4000A SCPI command table and helpers."""

from __future__ import annotations

import pytest

from scietex.hal.signal_generator.unit_technologies.utg4000a.commands import (
    CHANNEL_COMMANDS,
    SYSTEM_COMMANDS,
    CommandSpec,
    channel_query,
    channel_write,
    system_command,
)

CHANNEL_KEYS = {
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
    "output_enabled",
    "output_sync",
    "load_ohm",
    "inverted",
    "mode",
    "mod_type",
    "mod_source",
    "mod_wave",
    "mod_frequency_hz",
    "mod_depth_percent",
    "modulation_arb_name",
    "fsk_frequency_hz",
    "psk_phase_deg",
    "pwm_duty_percent",
    "sweep_type",
    "sweep_time_s",
    "sweep_start_hz",
    "sweep_stop_hz",
    "burst_type",
    "burst_period_s",
    "burst_phase_deg",
    "burst_cycles",
    "harmonic_type",
    "harmonic_order",
    "arb_mode",
    "trigger_source",
}

SYSTEM_KEYS = {
    "idn",
    "idn_uci",
    "system_info",
    "language",
    "beep",
    "lock",
    "error",
}

WRITE_VERIFIED = {
    "frequency_hz",
    "amplitude",
    "offset_v",
    "phase_deg",
    "duty_percent",
    "waveform",
    "output_enabled",
    "load_ohm",
    "output_sync",
    "mod_type",
    "sweep_type",
}

QUERY_ONLY = {"period_s", "arb_name", "mode", "modulation_arb_name"}

EXPECTED_ENUMS = {
    "waveform": ("SINe", "SQUare", "RAMP", "PULSe", "NOISe", "DC", "ARB", "HARMonic"),
    "amplitude_unit": ("VPP", "VRMS", "DBM"),
    "mode": ("CONTinue",),
    "mod_type": (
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
    ),
    "mod_source": ("INTernal", "EXTernal"),
    "mod_wave": ("SINe", "SQUare", "RAMP", "NOISe", "ARB"),
    "sweep_type": ("LINe", "LOG"),
    "burst_type": ("NCYC", "INF", "GATE"),
    "harmonic_type": ("ODD", "EVEN", "ALL", "USER"),
    "arb_mode": ("DDS",),
    "trigger_source": ("INTernal", "EXTernal", "MANual"),
}

EXPECTED_KINDS = {
    "waveform": "enum",
    "frequency_hz": "float",
    "period_s": "float",
    "amplitude": "float",
    "amplitude_unit": "enum",
    "offset_v": "float",
    "phase_deg": "float",
    "high_level_v": "float",
    "low_level_v": "float",
    "duty_percent": "float",
    "symmetry_percent": "float",
    "arb_name": "string",
    "output_enabled": "bool",
    "output_sync": "bool",
    "load_ohm": "float",
    "inverted": "bool",
    "mode": "enum",
    "mod_type": "enum",
    "mod_source": "enum",
    "mod_wave": "enum",
    "mod_frequency_hz": "float",
    "mod_depth_percent": "float",
    "modulation_arb_name": "string",
    "fsk_frequency_hz": "float",
    "psk_phase_deg": "float",
    "pwm_duty_percent": "float",
    "sweep_type": "enum",
    "sweep_time_s": "float",
    "sweep_start_hz": "float",
    "sweep_stop_hz": "float",
    "burst_type": "enum",
    "burst_period_s": "float",
    "burst_phase_deg": "float",
    "burst_cycles": "int",
    "harmonic_type": "enum",
    "harmonic_order": "int",
    "arb_mode": "enum",
    "trigger_source": "enum",
}


def _all_commands() -> list[str]:
    commands: list[str] = []
    for spec in (*CHANNEL_COMMANDS.values(), *SYSTEM_COMMANDS.values()):
        commands.append(spec.query)
        if spec.write is not None:
            commands.append(spec.write)
    return commands


def test_channel_keys_are_exact() -> None:
    assert set(CHANNEL_COMMANDS) == CHANNEL_KEYS
    assert len(CHANNEL_COMMANDS) == 38


def test_system_keys_are_exact() -> None:
    assert set(SYSTEM_COMMANDS) == SYSTEM_KEYS
    assert len(SYSTEM_COMMANDS) == 7


def test_spec_key_matches_dict_key() -> None:
    for key, spec in {**CHANNEL_COMMANDS, **SYSTEM_COMMANDS}.items():
        assert isinstance(spec, CommandSpec)
        assert spec.key == key


def test_channel_templates_use_channel_placeholder() -> None:
    for key, spec in CHANNEL_COMMANDS.items():
        assert "{n}" in spec.query, key
        assert spec.query.startswith(":CHANnel{n}:"), key
        if spec.write is not None:
            assert "{n}" in spec.write, key
            assert spec.write.startswith(":CHANnel{n}:"), key


def test_output_sync_uses_per_channel_leaf() -> None:
    spec = CHANNEL_COMMANDS["output_sync"]
    assert spec.query == ":CHANnel{n}:OUTPut:SYNC?"
    assert spec.write == ":CHANnel{n}:OUTPut:SYNC {value}"
    # The documented global :OUTPut:SYNC is rejected by the firmware (-113),
    # so the channel leaf must be present in front of it.
    assert spec.query.startswith(":CHANnel{n}:OUTPut:SYNC")
    assert spec.write is not None
    assert spec.write.startswith(":CHANnel{n}:OUTPut:SYNC")


def test_queries_are_terminated_with_question_mark() -> None:
    for spec in (*CHANNEL_COMMANDS.values(), *SYSTEM_COMMANDS.values()):
        assert spec.query.endswith("?"), spec.key


def test_write_form_is_space_separated() -> None:
    for key, spec in CHANNEL_COMMANDS.items():
        if spec.write is None:
            continue
        assert spec.write.endswith(" {value}"), key
        assert spec.write.count(" ") == 1, key
        assert "=" not in spec.write, key
        assert "," not in spec.write, key
    for spec in SYSTEM_COMMANDS.values():
        if spec.write is None:
            continue
        assert spec.write.endswith(" {value}"), spec.key
        assert spec.write.count(" ") == 1, spec.key


def test_forbidden_commands_absent() -> None:
    for command in _all_commands():
        rendered = command.lstrip(":")
        assert not rendered.upper().startswith("SOURC"), command
        assert "STATe" not in command, command
        assert ":CHANnel{n}:FREQuency" not in command, command
        assert "*OPC?" not in command, command
        assert "*ESR?" not in command, command
        assert "*STB?" not in command, command
        assert ":SYST:VERS" not in command, command
        assert ":SYSTem:VERS" not in command, command
        assert ":DATA" not in command, command
        _assert_source_is_legal(command)


def _assert_source_is_legal(command: str) -> None:
    path = command.split(" ", 1)[0].rstrip("?")
    tokens = [token for token in path.split(":") if token]
    for index, token in enumerate(tokens):
        if token.upper() != "SOURCE":
            continue
        parent = tokens[index - 1].upper() if index else ""
        assert parent in {"MOD", "TRIGGER"}, command


def test_enum_values_are_exact() -> None:
    for key, expected in EXPECTED_ENUMS.items():
        assert CHANNEL_COMMANDS[key].enum_values == expected, key


def test_non_enum_specs_have_no_enum_values() -> None:
    for key, spec in CHANNEL_COMMANDS.items():
        if spec.value_kind != "enum":
            assert spec.enum_values == (), key


def test_value_kinds_are_exact() -> None:
    for key, expected in EXPECTED_KINDS.items():
        assert CHANNEL_COMMANDS[key].value_kind == expected, key


def test_query_only_keys_have_no_write_template() -> None:
    for key in QUERY_ONLY:
        assert CHANNEL_COMMANDS[key].write is None, key


def test_verified_read_is_universal() -> None:
    for spec in (*CHANNEL_COMMANDS.values(), *SYSTEM_COMMANDS.values()):
        assert spec.verified_read is True, spec.key


def test_verified_write_flags_are_exact() -> None:
    for key, spec in CHANNEL_COMMANDS.items():
        expected = key in WRITE_VERIFIED
        assert spec.verified_write is expected, key
    for spec in SYSTEM_COMMANDS.values():
        assert spec.verified_write is False, spec.key


def test_channel_query_formats_index() -> None:
    assert channel_query("frequency_hz", 2) == ":CHANnel2:BASE:FREQuency?"
    assert channel_query("load_ohm", 1) == ":CHANnel1:LOAD?"
    assert channel_query("output_sync", 1) == ":CHANnel1:OUTPut:SYNC?"


@pytest.mark.parametrize("n", [0, -1, -10, True, 1.5, "1"])
def test_channel_query_rejects_bad_index(n: object) -> None:
    with pytest.raises(ValueError):
        channel_query("frequency_hz", n)  # type: ignore[arg-type]


def test_channel_write_formats_value() -> None:
    assert channel_write("frequency_hz", 1, "1000") == ":CHANnel1:BASE:FREQuency 1000"
    assert channel_write("waveform", 2, "SINe") == ":CHANnel2:BASE:WAVE SINe"
    assert channel_write("output_sync", 1, "OFF") == ":CHANnel1:OUTPut:SYNC OFF"


def test_channel_write_rejects_query_only() -> None:
    for key in QUERY_ONLY:
        with pytest.raises(ValueError):
            channel_write(key, 1, "1")


def test_channel_write_rejects_bad_index() -> None:
    with pytest.raises(ValueError):
        channel_write("frequency_hz", 0, "1")


def test_helper_unknown_key_raises() -> None:
    with pytest.raises(KeyError):
        channel_query("does_not_exist", 1)
    with pytest.raises(KeyError):
        channel_write("does_not_exist", 1, "1")
    with pytest.raises(KeyError):
        system_command("does_not_exist")


def test_system_command_returns_query() -> None:
    assert system_command("idn") == "*IDN?"
    assert system_command("idn_uci") == ":IDN?"
    assert system_command("system_info") == ":SYSTem:INFO?"
    assert system_command("language") == ":SYSTem:LANG?"
    assert system_command("beep") == ":SYSTem:BEEP?"
    assert system_command("lock") == ":SYSTem:LOCK?"
    assert system_command("error") == ":SYSTem:ERR?"
