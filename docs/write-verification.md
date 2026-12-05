# Write verification record (UTG4162A)

This is the evidence behind the `verified_write=True` flags in
`commands.py`. The probe is idempotent: for each setting it reads the current
token, writes that exact token back, re-reads, and confirms the physical value
is unchanged with a clean error queue. It never writes a different value and
reverts on any unexpected change. Date: 2026-12-05. Firmware: `V2.00.0013`.

## Idempotent round-trips (channel 1)

Columns are `param | write form | before | after | unchanged | :SYST:ERR?`.

| param | write form | before | after | unchanged | error |
| --- | --- | --- | --- | --- | --- |
| `:CHANnel1:BASE:FREQuency` | `:CHANnel1:BASE:FREQuency 1.000000e+04` | `1.000000e+04` | `1.000000e+04` | yes | `0,"No error"` |
| `:CHANnel1:BASE:AMPLitude` | `:CHANnel1:BASE:AMPLitude 1.000000e-01` | `1.000000e-01` | `1.000000e-01` | yes | `0,"No error"` |
| `:CHANnel1:BASE:OFFSet` | `:CHANnel1:BASE:OFFSet 0.000000e+00` | `0.000000e+00` | `0.000000e+00` | yes | `0,"No error"` |
| `:CHANnel1:BASE:PHASe` | `:CHANnel1:BASE:PHASe 0.000000e+00` | `0.000000e+00` | `0.000000e+00` | yes | `0,"No error"` |
| `:CHANnel1:BASE:DUTY` | `:CHANnel1:BASE:DUTY 5.000000e+01` | `5.000000e+01` | `5.000000e+01` | yes | `0,"No error"` |
| `:CHANnel1:BASE:WAVE` | `:CHANnel1:BASE:WAVE SQUare` | `SQUare` | `SQUare` | yes | `0,"No error"` |
| `:CHANnel1:OUTPut` | `:CHANnel1:OUTPut 0` | `0` | `0` | yes | `0,"No error"` |
| `:CHANnel1:LOAD` | `:CHANnel1:LOAD 1000` | `1000` | `1000` | yes | `0,"No error"` |
| `:CHANnel1:MOD:TYPE` | `:CHANnel1:MOD:TYPE AM` | `AM` | `AM` | yes | `0,"No error"` |
| `:CHANnel1:SWEep:TYPE` | `:CHANnel1:SWEep:TYPE LINe` | `LINe` | `LINe` | yes | `0,"No error"` |
| `:CHANnel1:OUTPut:SYNC` | `:CHANnel1:OUTPut:SYNC ON` | `ON` | `ON` | yes | `0,"No error"` |
| `:CHANnel2:OUTPut:SYNC` | `:CHANnel2:OUTPut:SYNC ON` | `ON` | `ON` | yes | `0,"No error"` |

Before and after are identical in every row, so the eleven setters are marked
`verified_write=True`: `waveform`, `frequency_hz`, `amplitude`, `offset_v`,
`phase_deg`, `duty_percent`, `output_enabled`, `output_sync`, `load_ohm`,
`mod_type`, `sweep_type`. Every other setter remains unverified.

The sync setting is exposed through one global API pair (`get_output_sync` /
`set_output_sync`, channel 1) but lives under the per-channel leaf. The
documented global form `:OUTPut:SYNC` is dead on this firmware: the query
returns an empty reply, the write is rejected with
`-113,"Undefined header"`, and neither affects the channel state.

One observation outside the per-parameter rows: after probing,
`:CHANnel1:MODE?` reports `MODulation` while channel 2 reports `CONTinue`. The
probe never writes `MODE` and both outputs stayed disabled. Whether re-writing
the already-selected `MOD:TYPE` switches the channel into modulation mode is
unconfirmed.

## Syntax probes (`:CHANnel1:BASE:FREQuency`)

All probes replay the same physical value, so any row is idempotent.

| probe | command | before | after | unchanged | error |
| --- | --- | --- | --- | --- | --- |
| space, leading colon (reference) | `:CHANnel1:BASE:FREQuency 1.000000e+04` | `1.000000e+04` | `1.000000e+04` | yes | `0,"No error"` |
| space, no leading colon | `CHANnel1:BASE:FREQuency 1.000000e+04` | `1.000000e+04` | `1.000000e+04` | yes | `0,"No error"` |
| equals separator | `:CHANnel1:BASE:FREQuency = 1.000000e+04` | `1.000000e+04` | `1.000000e+04` | yes | `-101,"Invalid character"` |
| comma separator | `:CHANnel1:BASE:FREQuency,1.000000e+04` | `1.000000e+04` | `1.000000e+04` | yes | `-101,"Invalid character"` |
| plain integer value | `:CHANnel1:BASE:FREQuency 10000` | `1.000000e+04` | `1.000000e+04` | yes | `0,"No error"` |
| scientific value (read token) | `:CHANnel1:BASE:FREQuency 1.000000e+04` | `1.000000e+04` | `1.000000e+04` | yes | `0,"No error"` |

Findings:

- A single space is the only accepted separator. `=` and `,` are rejected with
  `-101,"Invalid character"` and do not change state.
- The leading colon is optional; both spellings are accepted.
- `10000` and `1.000000e+04` are the same physical value; comparison must be
  numeric.
- Enum tokens are case-insensitive: `SQUARE` was accepted and read back as
  `SQUare`; `LINE` was accepted and read back as `LINe`; `OFF` was accepted for
  the output and read back as `0`.
- A query sent without a trailing newline still returned
  `b'1.000000e+04 \r\n'`; a CRLF-terminated query works. The driver nonetheless
  terminates every write with `\n` for consistency.

## Scope

Eleven setters were probed: ten on channel 1 plus `output_sync` on both
channels. The remaining setters
(`amplitude_unit`, `high_level_v`, `low_level_v`, `symmetry_percent`,
`inverted`, `mod_source`, `mod_wave`, `mod_frequency_hz`,
`mod_depth_percent`, `fsk_frequency_hz`, `psk_phase_deg`, `pwm_duty_percent`,
`sweep_time_s`, `sweep_start_hz`, `sweep_stop_hz`, `burst_type`,
`burst_period_s`, `burst_phase_deg`, `burst_cycles`, `harmonic_type`,
`harmonic_order`, `arb_mode`, `trigger_source`) are documented in the reference
but remain unverified.
