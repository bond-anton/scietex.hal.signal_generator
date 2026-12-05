"""Write-side behaviour of the UTG4162A driver against the stateful fake."""

from __future__ import annotations

import pytest

from scietex.hal.signal_generator.base.capabilities import (
    AmplitudeUnit,
    ArbMode,
    BurstType,
    HarmonicType,
    ModulationSource,
    ModulationType,
    ModulationWave,
    SweepType,
    TriggerSource,
    Waveform,
)
from scietex.hal.signal_generator.base.errors import (
    ScpiCommandError,
    UnsupportedCapabilityError,
)
from scietex.hal.signal_generator.unit_technologies.utg4000a import UTG4162A
from tests.unit_technologies.fake_generator import FakeGeneratorTransport

SETTERS = [
    ("set_waveform", (1, Waveform.SINE), ":CHANnel1:BASE:WAVE SINe"),
    ("set_frequency_hz", (2, 1e6), ":CHANnel2:BASE:FREQuency 1000000"),
    ("set_period_s", (1, 1e-4), ":CHANnel1:BASE:FREQuency 10000"),
    ("set_amplitude", (1, 2.0), ":CHANnel1:BASE:AMPLitude 2"),
    ("set_amplitude_unit", (1, AmplitudeUnit.VRMS), ":CHANnel1:AMPLitude:UNIT VRMS"),
    ("set_offset_v", (1, 1.5), ":CHANnel1:BASE:OFFSet 1.5"),
    ("set_phase_deg", (1, 90.0), ":CHANnel1:BASE:PHASe 90"),
    ("set_high_level_v", (1, 2.0), ":CHANnel1:BASE:HIGH 2"),
    ("set_low_level_v", (1, -2.0), ":CHANnel1:BASE:LOW -2"),
    ("set_duty_percent", (2, 25.0), ":CHANnel2:BASE:DUTY 25"),
    ("set_symmetry_percent", (1, 75.0), ":CHANnel1:RAMP:SYMMetry 75"),
    ("set_output_enabled", (1, True), ":CHANnel1:OUTPut ON"),
    ("set_output_sync", (False,), ":CHANnel1:OUTPut:SYNC OFF"),
    ("set_load_ohm", (1, 50.0), ":CHANnel1:LOAD 50"),
    ("set_inverted", (2, True), ":CHANnel2:INV ON"),
    ("set_modulation_type", (1, ModulationType.FM), ":CHANnel1:MOD:TYPE FM"),
    (
        "set_modulation_source",
        (1, ModulationSource.EXTERNAL),
        ":CHANnel1:MOD:SOURce EXTernal",
    ),
    (
        "set_modulation_wave",
        (1, ModulationWave.RAMP_DOWN),
        ":CHANnel1:MOD:WAVE DNRamp",
    ),
    (
        "set_modulation_frequency_hz",
        (1, 1e3),
        ":CHANnel1:MOD:FREQuency 1000",
    ),
    ("set_modulation_depth_percent", (1, 50.0), ":CHANnel1:MOD:DEPTh 50"),
    ("set_fsk_frequency_hz", (1, 1e5), ":CHANnel1:FSK:FREQuency 100000"),
    ("set_psk_phase_deg", (1, 45.0), ":CHANnel1:PSK:PHASe 45"),
    ("set_pwm_duty_percent", (1, 30.0), ":CHANnel1:PWM:DUTY 30"),
    ("set_sweep_type", (1, SweepType.LOGARITHMIC), ":CHANnel1:SWEep:TYPE LOG"),
    ("set_sweep_time_s", (1, 0.5), ":CHANnel1:SWEep:TIME 0.5"),
    ("set_sweep_start_hz", (1, 100.0), ":CHANnel1:SWEep:FREQuency:STARt 100"),
    ("set_sweep_stop_hz", (1, 200.0), ":CHANnel1:SWEep:FREQuency:STOP 200"),
    ("set_burst_type", (1, BurstType.INFINITE), ":CHANnel1:BURSt:TYPE INF"),
    ("set_burst_period_s", (1, 0.01), ":CHANnel1:BURSt:PERiod 0.01"),
    ("set_burst_phase_deg", (1, 180.0), ":CHANnel1:BURSt:PHASe 180"),
    ("set_burst_cycles", (1, 5), ":CHANnel1:BURSt:CYCles 5"),
    ("set_harmonic_type", (1, HarmonicType.EVEN), ":CHANnel1:HARMonic:TYPE EVEN"),
    ("set_harmonic_order", (1, 3), ":CHANnel1:HARMonic:ORDER 3"),
    ("set_arb_mode", (1, ArbMode.DDS), ":CHANnel1:ARB:MODE DDS"),
    (
        "set_trigger_source",
        (1, TriggerSource.EXTERNAL),
        ":CHANnel1:TRIGger:SOURce EXTernal",
    ),
]

ENUM_STRINGS = [
    ("set_waveform", (1, "square"), ":CHANnel1:BASE:WAVE SQUare"),
    ("set_modulation_wave", (1, "ramp_down"), ":CHANnel1:MOD:WAVE DNRamp"),
    ("set_sweep_type", (1, "LINEAR"), ":CHANnel1:SWEep:TYPE LINe"),
    ("set_burst_type", (1, "n_cycle"), ":CHANnel1:BURSt:TYPE NCYC"),
    ("set_harmonic_type", (1, "even"), ":CHANnel1:HARMonic:TYPE EVEN"),
    ("set_modulation_type", (1, "fm"), ":CHANnel1:MOD:TYPE FM"),
    ("set_amplitude_unit", (1, "vrms"), ":CHANnel1:AMPLitude:UNIT VRMS"),
    ("set_trigger_source", (1, "ext"), ":CHANnel1:TRIGger:SOURce EXTernal"),
    ("set_modulation_source", (1, "EXT"), ":CHANnel1:MOD:SOURce EXTernal"),
]

INVALID = [
    ("set_output_enabled", (1, 1)),
    ("set_inverted", (1, "ON")),
    ("set_frequency_hz", (1, True)),
    ("set_frequency_hz", (True, 1e4)),
    ("set_frequency_hz", (0, 1e4)),
    ("set_frequency_hz", (1, 1e9)),
    ("set_frequency_hz", (1, 1e-9)),
    ("set_frequency_hz", (1, "1000")),
    ("set_amplitude", (1, 100.0)),
    ("set_offset_v", (1, 10.0)),
    ("set_load_ohm", (1, 0.0)),
    ("set_duty_percent", (1, 101.0)),
    ("set_symmetry_percent", (1, -1.0)),
    ("set_burst_cycles", (1, 1.5)),
    ("set_burst_cycles", (1, 0)),
    ("set_harmonic_order", (1, 1)),
    ("set_sweep_time_s", (1, 0.0)),
]


@pytest.mark.parametrize(("method", "args", "expected"), SETTERS)
async def test_each_setter_emits_the_device_dialect_and_polls_errors(
    method: str, args: tuple[object, ...], expected: str
) -> None:
    fake = FakeGeneratorTransport()
    async with UTG4162A(transport=fake) as gen:
        await getattr(gen, method)(*args)

    assert fake.commands == [expected, ":SYST:ERR?"]
    header, separator, value = expected.partition(" ")
    assert header.startswith(":")
    assert separator == " "
    assert value
    assert " " not in value
    assert "=" not in expected
    assert "," not in expected


async def test_set_period_writes_the_reciprocal_frequency() -> None:
    fake = FakeGeneratorTransport()
    async with UTG4162A(transport=fake) as gen:
        await gen.set_period_s(1, 1e-6)
        frequency = await gen.get_frequency_hz(1)

    assert fake.data_commands[0] == ":CHANnel1:BASE:FREQuency 1000000"
    assert frequency == 1e6


@pytest.mark.parametrize(("method", "args", "expected"), ENUM_STRINGS)
async def test_enum_strings_are_canonicalized_to_device_tokens(
    method: str, args: tuple[object, ...], expected: str
) -> None:
    fake = FakeGeneratorTransport()
    async with UTG4162A(transport=fake) as gen:
        await getattr(gen, method)(*args)

    assert fake.data_commands == [expected]


async def test_a_device_error_after_a_write_names_the_offending_command() -> None:
    fake = FakeGeneratorTransport()
    fake.script_error(-113, "Undefined header")
    async with UTG4162A(transport=fake) as gen:
        with pytest.raises(ScpiCommandError) as caught:
            await gen.set_frequency_hz(1, 1e4)

    assert caught.value.code == -113
    assert caught.value.message == "Undefined header"
    assert caught.value.command == ":CHANnel1:BASE:FREQuency 10000"


async def test_unimplemented_capabilities_raise_before_touching_the_bus() -> None:
    fake = FakeGeneratorTransport()
    async with UTG4162A(transport=fake) as gen:
        with pytest.raises(UnsupportedCapabilityError):
            await gen.set_load_high_z(1)
        with pytest.raises(UnsupportedCapabilityError):
            await gen.upload_arb(1, "wave", [0.0, 1.0])

    assert fake.writes == []


@pytest.mark.parametrize(("method", "args"), INVALID)
async def test_invalid_arguments_are_rejected_before_any_write(
    method: str, args: tuple[object, ...]
) -> None:
    fake = FakeGeneratorTransport()
    async with UTG4162A(transport=fake) as gen:
        with pytest.raises(ValueError):
            await getattr(gen, method)(*args)

    assert fake.writes == []
