#!/usr/bin/env python3
"""Render the UTG4000A SCPI command tables as stable markdown.

The single source of truth is
``scietex.hal.signal_generator.unit_technologies.utg4000a.commands``: the
``CHANNEL_COMMANDS`` and ``SYSTEM_COMMANDS`` dictionaries, in insertion order.

Modes:
    (default)          print the rendered block to stdout
    --update FILE      replace the content between the markers in FILE
    --check FILE       exit non-zero when FILE no longer matches the tables

No third-party dependencies.
"""

from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

_commands = importlib.import_module(
    "scietex.hal.signal_generator.unit_technologies.utg4000a.commands"
)
CHANNEL_COMMANDS = _commands.CHANNEL_COMMANDS
SYSTEM_COMMANDS = _commands.SYSTEM_COMMANDS

BEGIN = "<!-- BEGIN COMMANDS -->"
END = "<!-- END COMMANDS -->"

_HEADER = "| key | query | write | kind | enums | verified | note |"
_RULE = "| --- | --- | --- | --- | --- | --- | --- |"


def _escape(text: str) -> str:
    """Escape a markdown table cell."""
    return text.replace("|", "\\|")


def _write_cell(write: str | None) -> str:
    if write is None:
        return "(read-only)"
    return f"`{write}`"


def _table(specs: dict[str, object]) -> str:
    rows = [_HEADER, _RULE]
    for key, spec in specs.items():
        enums = ""
        if spec.enum_values:
            enums = ", ".join(f"`{value}`" for value in spec.enum_values)
        verified = "read + write" if spec.verified_write else "read"
        rows.append(
            f"| `{key}` | `{spec.query}` | {_write_cell(spec.write)} "
            f"| {spec.value_kind} | {enums} | {verified} "
            f"| {_escape(spec.note)} |"
        )
    return "\n".join(rows)


def render() -> str:
    """Return the full markdown block for both command tables."""
    channel = (
        f"**Channel commands** ({len(CHANNEL_COMMANDS)} settings)\n\n"
        f"{_table(CHANNEL_COMMANDS)}"
    )
    system = (
        f"**System commands** ({len(SYSTEM_COMMANDS)} settings)\n\n"
        f"{_table(SYSTEM_COMMANDS)}"
    )
    return f"{channel}\n\n{system}"


def _split(text: str, path: Path) -> tuple[str, str]:
    start = text.find(BEGIN)
    end = text.find(END)
    if start == -1 or end == -1 or end < start:
        raise SystemExit(f"{path}: missing {BEGIN} / {END} markers")
    return text[: start + len(BEGIN)], text[end:]


def update(path: Path) -> None:
    """Rewrite the marked block in ``path`` with the rendered tables."""
    text = path.read_text(encoding="utf-8")
    head, tail = _split(text, path)
    path.write_text(f"{head}\n{render()}\n{tail}", encoding="utf-8")


def check(path: Path) -> int:
    """Return 0 when the marked block is current, 1 when stale."""
    text = path.read_text(encoding="utf-8")
    start = text.find(BEGIN)
    end = text.find(END)
    if start == -1 or end == -1 or end < start:
        print(f"{path}: missing {BEGIN} / {END} markers", file=sys.stderr)
        return 2
    inner = text[start + len(BEGIN) : end]
    if inner != f"\n{render()}\n":
        print(f"{path}: command tables are stale; run --update", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--update", type=Path, metavar="FILE")
    mode.add_argument("--check", type=Path, metavar="FILE")
    args = parser.parse_args(argv)

    if args.update is not None:
        update(args.update)
        return 0
    if args.check is not None:
        return check(args.check)
    print(render())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
