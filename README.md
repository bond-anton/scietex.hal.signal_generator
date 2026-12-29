# scietex.hal.signal_generator

An asynchronous Python HAL for signal generators, driven over VXI-11 (LAN). The
first supported model is the Uni-T UTG4162A.

## Supported devices

| Model | Channels | Sine range | Transport | Firmware verified |
| --- | --- | --- | --- | --- |
| Uni-T UTG4162A | 2 | 160 MHz | VXI-11 (LAN) | V2.00.0013 |

## Install

```bash
pip install scietex.hal.signal_generator[vxi11]
```

The `vxi11` extra pulls `scietex.vxi11`, a native asyncio VXI-11 client with
zero runtime dependencies, so every device call stays on the event loop with
no thread hops.

For development, install everything editable:

```bash
pip install -e ".[dev,test,lint,vxi11]"
```

## Quickstart

Configure channel 1 as a 1 kHz, 1 Vpp sine and enable its output:

```python
import asyncio

from scietex.hal.signal_generator.base import AmplitudeUnit, Waveform
from scietex.hal.signal_generator.unit_technologies.utg4000a import UTG4162A


async def main() -> None:
    async with UTG4162A("192.168.0.134") as generator:
        identity = await generator.identify()
        print(f"identity: {identity.raw}")

        await generator.set_waveform(1, Waveform.SINE)
        await generator.set_frequency_hz(1, 1_000.0)
        await generator.set_amplitude_unit(1, AmplitudeUnit.VPP)
        await generator.set_amplitude(1, 1.0)
        await generator.set_offset_v(1, 0.0)
        await generator.set_output_enabled(1, True)

        state = await generator.read_state(1)
        print(state)


asyncio.run(main())
```

The driver can also be resolved by name through the registry, which is the path
a caller uses when the concrete model is not known at import time:

```python
import asyncio

from scietex.hal.signal_generator.registry import (
    open_signal_generator,
    resolve_driver,
)


async def main() -> None:
    async with open_signal_generator("192.168.0.134") as gen:
        state = await gen.read_state()
        for channel in state.channels:
            print(channel.channel, channel.carrier.frequency_hz, channel.output.enabled)

    driver_cls = resolve_driver("utg4162a")  # the UTG4162A class
    generator = driver_cls("192.168.0.134")
    print(generator.host)


asyncio.run(main())
```

`resolve_driver` looks drivers up through the package entry points, so it needs
the package installed, not just the source tree on `sys.path`.

## SCPI dialect

The UTG4000A family does not follow the common `:SOURce` tree: the carrier lives
under `:CHANnel<n>:BASE:*`, so a frequency is `:CHANnel1:BASE:FREQuency?`, not
`:SOUR1:FREQ?`. The full command map, the rejected spellings and the
write-verification evidence are in
[docs/utg4000a-scpi-reference.md](docs/utg4000a-scpi-reference.md).

## Documentation

- [docs/utg4000a-scpi-reference.md](docs/utg4000a-scpi-reference.md) — accepted
  commands, dialect notes, error handling.
- [docs/transport.md](docs/transport.md) — transport backends and the SCPI
  client.
- [docs/write-verification.md](docs/write-verification.md) — live write
  verification on the bench unit.
- [examples/configure_channel.py](examples/configure_channel.py) — configure a
  channel.
- [examples/monitor_state.py](examples/monitor_state.py) — read-only state dump.

## Testing

```bash
pytest
```

Hardware tests are gated by `RUN_HARDWARE_TESTS=1`; without the variable they
skip, so a plain `pytest` run needs no instrument. They target
`192.168.0.134` by default; set `SIGNAL_GENERATOR_HOST` to another address.
`tox -e hardware` sets the gate and runs `tests/hardware`.

Lint, formatting and type checks:

```bash
tox -e format,lint,type
```

`format` and `lint` run `ruff`, `type` runs `ty`.

## License

MIT — see [LICENSE](LICENSE). Source:
<https://github.com/bond-anton/scietex.hal.signal_generator>.
