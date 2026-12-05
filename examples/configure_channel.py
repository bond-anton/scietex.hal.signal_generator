"""Configure UTG4162A channel 1: sine, 1 kHz, 1 Vpp, output on.

Run against the bench unit:

    python examples/configure_channel.py --host 192.168.0.134
"""

from __future__ import annotations

import argparse
import asyncio

from scietex.hal.signal_generator.base import AmplitudeUnit, Waveform
from scietex.hal.signal_generator.unit_technologies.utg4000a import UTG4162A


async def main(host: str) -> None:
    """Connect, configure channel 1, print its state, and disconnect."""
    async with UTG4162A(host) as generator:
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


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="192.168.0.134")
    return parser.parse_args()


if __name__ == "__main__":
    asyncio.run(main(_parse_args().host))
