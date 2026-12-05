"""Scietex signal generator HAL package.

A signal generator driver exposes its capability set, its state snapshot, and
the transport-agnostic control contract that concrete drivers implement. The
registry resolves drivers through installed entry points so callers can stay
independent of a concrete model class.
"""

from .base import (
    BaseSignalGenerator,
    GeneratorState,
    ScpiCommandError,
    ScpiError,
    ScpiParseError,
    SignalGeneratorCapabilities,
    SignalGeneratorError,
    SignalGeneratorProtocol,
    SignalGeneratorState,
    TransportError,
    UnsupportedCapabilityError,
)
from .registry import (
    DEFAULT_DRIVER,
    DRIVER_ENTRY_POINT_GROUP,
    UnknownDriverError,
    discover_drivers,
    driver_for_identity,
    open_signal_generator,
    resolve_driver,
)
from .unit_technologies import UTG4162A, UTG4000AFamily
from .version import __version__

__all__ = [
    "DEFAULT_DRIVER",
    "DRIVER_ENTRY_POINT_GROUP",
    "UTG4000AFamily",
    "UTG4162A",
    "BaseSignalGenerator",
    "GeneratorState",
    "ScpiCommandError",
    "ScpiError",
    "ScpiParseError",
    "SignalGeneratorCapabilities",
    "SignalGeneratorError",
    "SignalGeneratorProtocol",
    "SignalGeneratorState",
    "TransportError",
    "UnknownDriverError",
    "UnsupportedCapabilityError",
    "__version__",
    "discover_drivers",
    "driver_for_identity",
    "open_signal_generator",
    "resolve_driver",
]
