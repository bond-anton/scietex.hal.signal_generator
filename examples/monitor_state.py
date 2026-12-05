"""Print the UTG4162A channel state; optionally poll a read-only snapshot.

This example never writes to the instrument. Run against the bench unit:

    python examples/monitor_state.py --host 192.168.0.134

Poll every two seconds:

    python examples/monitor_state.py --interval 2
"""

from __future__ import annotations

import argparse
import asyncio

from scietex.hal.signal_generator.base import ChannelState
from scietex.hal.signal_generator.unit_technologies.utg4000a import UTG4162A


def _format_channel(state: ChannelState) -> str:
    carrier = state.carrier
    output = state.output
    return (
        f"ch{state.channel}: mode={state.mode} "
        f"wave={carrier.waveform} freq={carrier.frequency_hz} Hz "
        f"amp={carrier.amplitude} offset={carrier.offset_v} V "
        f"load={output.load} out={output.enabled}"
    )


async def _dump(generator: UTG4162A) -> None:
    state = await generator.read_state()
    for channel in state.channels:
        print(_format_channel(channel))


async def main(host: str, interval: float | None) -> None:
    """Connect, dump all channels, and poll read-only when asked."""
    async with UTG4162A(host) as generator:
        if interval is None:
            await _dump(generator)
            return
        while True:
            await _dump(generator)
            await asyncio.sleep(interval)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="192.168.0.134")
    parser.add_argument(
        "--interval",
        type=float,
        default=None,
        help="seconds between read-only polls; omit for a single dump",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    asyncio.run(main(args.host, args.interval))
