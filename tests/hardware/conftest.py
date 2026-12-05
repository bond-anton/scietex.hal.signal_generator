"""Fixtures for the opt-in live tests.

The live suite is skipped unless ``RUN_HARDWARE_TESTS=1``. The instrument address
comes from ``SIGNAL_GENERATOR_HOST`` and defaults to the bench unit.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator

import pytest

from scietex.hal.signal_generator import (
    SignalGeneratorProtocol,
    open_signal_generator,
)

HOST = os.environ.get("SIGNAL_GENERATOR_HOST", "192.168.0.134")


@pytest.fixture(scope="session")
def host() -> str:
    """Instrument address for the live suite."""
    return HOST


@pytest.fixture(scope="session")
async def generator(host: str) -> AsyncIterator[SignalGeneratorProtocol]:
    """One connected generator shared by the live tests."""
    driver = open_signal_generator(host)
    await driver.connect()
    try:
        yield driver
    finally:
        await driver.close()
