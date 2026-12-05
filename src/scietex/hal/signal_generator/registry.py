"""Driver discovery, resolution and construction.

Drivers advertise themselves through the
``scietex.hal.signal_generator.drivers`` entry point group declared in this
package's ``pyproject.toml``. Consumers resolve a driver by its entry point name
rather than by a dotted class path, so the stored identifier stays stable when
modules move.

Entry points are read from installed distribution metadata. A driver added only
to the source tree appears after the package is reinstalled.
"""

from __future__ import annotations

from collections.abc import Callable
from importlib import metadata
from typing import cast

from .base.data import DeviceIdentity
from .base.errors import SignalGeneratorError
from .base.protocol import SignalGeneratorProtocol

DRIVER_ENTRY_POINT_GROUP = "scietex.hal.signal_generator.drivers"
"""The entry point group every driver package declares."""

DEFAULT_DRIVER = "utg4162a"
"""Entry point name opened when the caller does not name a driver."""

DriverClass = type[SignalGeneratorProtocol]
DriverFactory = Callable[[str], SignalGeneratorProtocol]

__all__ = [
    "DEFAULT_DRIVER",
    "DRIVER_ENTRY_POINT_GROUP",
    "UnknownDriverError",
    "discover_drivers",
    "driver_for_identity",
    "open_signal_generator",
    "resolve_driver",
]


class UnknownDriverError(SignalGeneratorError, KeyError):
    """No advertised driver matches the requested name.

    Subclasses both :class:`SignalGeneratorError` and :class:`KeyError` so a
    caller can catch either the package base class or the mapping-style miss.
    """

    def __str__(self) -> str:
        return str(self.args[0]) if self.args else ""


def discover_drivers() -> dict[str, DriverClass]:
    """Map every advertised driver's entry point name to its class.

    Entry points are loaded lazily on the first call, so importing this module
    never imports a driver or a transport backend.

    Returns:
        dict[str, DriverClass]: Entry point name to driver class, sorted by name.

    Raises:
        SignalGeneratorError: If an entry point cannot be loaded. The message
            names the offending entry point.
        TypeError: If an entry point resolves to something that is not a class.
    """
    discovered: dict[str, DriverClass] = {}
    for entry_point in metadata.entry_points(group=DRIVER_ENTRY_POINT_GROUP):
        name = entry_point.name
        try:
            driver = entry_point.load()
        except Exception as exc:
            raise SignalGeneratorError(
                f"failed to load signal generator driver entry point {name!r} "
                f"from group {DRIVER_ENTRY_POINT_GROUP!r}: {exc}"
            ) from exc
        if not isinstance(driver, type):
            raise TypeError(
                f"entry point {name!r} resolved to {type(driver).__name__}, not a class"
            )
        discovered[name] = cast(DriverClass, driver)
    return dict(sorted(discovered.items()))


def resolve_driver(name: str) -> DriverClass:
    """Resolve a single driver by entry point name, case-insensitively.

    Args:
        name: Entry point name, e.g. ``utg4162a``.

    Returns:
        DriverClass: The driver class.

    Raises:
        UnknownDriverError: If no advertised driver carries that name. The
            message lists the names that are available.
    """
    drivers = discover_drivers()
    folded = name.casefold()
    for entry_name, driver in drivers.items():
        if entry_name.casefold() == folded:
            return driver
    available = ", ".join(drivers) or "none"
    raise UnknownDriverError(
        f"unknown signal generator driver {name!r}: not advertised under "
        f"{DRIVER_ENTRY_POINT_GROUP!r}; available: {available}"
    )


def _model_tokens(driver: DriverClass) -> tuple[str, ...]:
    """Collect the public model identifiers a driver exposes.

    An explicit ``models``, ``model``, ``model_family`` or ``model_prefixes``
    class attribute wins when present. The shipped UTG4000A driver exposes none
    of them, so its class name, ``display_name`` and the leaf of ``label`` are
    the fallback. Capabilities describe behaviour, not identity, and are
    deliberately not consulted.
    """
    tokens: list[str] = []

    def add(value: object) -> None:
        if isinstance(value, str):
            tokens.append(value)
        elif isinstance(value, (tuple, list)):
            tokens.extend(str(item) for item in value)

    add(getattr(driver, "models", None))
    add(getattr(driver, "model", None))
    add(getattr(driver, "model_family", None))
    add(getattr(driver, "model_prefixes", None))
    add(driver.__name__)
    add(getattr(driver, "display_name", None))
    label = getattr(driver, "label", None)
    if isinstance(label, str):
        add(label.rpartition(".")[2])

    normalized: list[str] = []
    for token in tokens:
        # ``display_name`` is prose, so split it into words as well as keeping
        # the full string.
        for candidate in (token, *token.replace("-", " ").split()):
            stripped = candidate.strip()
            if stripped and stripped not in normalized:
                normalized.append(stripped)
    return tuple(normalized)


def _match_score(model: str, tokens: tuple[str, ...]) -> int:
    """Return 2 for an exact model token, 1 for a prefix, 0 for no match."""
    score = 0
    for token in tokens:
        candidate = token.casefold()
        if not candidate:
            continue
        if candidate == model:
            return 2
        if model.startswith(candidate) or candidate.startswith(model):
            score = 1
    return score


def driver_for_identity(identity: DeviceIdentity) -> DriverClass:
    """Select the advertised driver that matches a device's model string.

    Matching is case-insensitive against every driver's explicit model
    attributes when present, then against its class name, ``display_name`` and
    ``label`` leaf. An exact token wins over a prefix match.

    Args:
        identity: A parsed ``*IDN?`` response. Only :attr:`DeviceIdentity.model`
            is read.

    Returns:
        DriverClass: The best matching driver class.

    Raises:
        SignalGeneratorError: If the identity has no model, or no advertised
            driver matches it. The message lists the available drivers.
    """
    drivers = discover_drivers()
    available = (
        ", ".join(f"{name} ({driver.__name__})" for name, driver in drivers.items())
        or "none"
    )

    model = (identity.model or "").strip().casefold()
    if not model:
        raise SignalGeneratorError(
            "cannot select a signal generator driver: the device identity has "
            f"no model; available: {available}"
        )

    best_driver: DriverClass | None = None
    best_score = 0
    for driver in drivers.values():
        score = _match_score(model, _model_tokens(driver))
        if score > best_score:
            best_driver, best_score = driver, score

    if best_driver is None:
        raise SignalGeneratorError(
            f"no signal generator driver matches device model "
            f"{identity.model!r}; available: {available}"
        )
    return best_driver


def open_signal_generator(
    host: str = "192.168.0.134", *, driver: str | None = None
) -> SignalGeneratorProtocol:
    """Construct an unconnected generator for ``host``.

    The caller connects it, either explicitly with ``await .connect()`` or by
    using it as an async context manager.

    Args:
        host: Instrument address used by the driver's default transport.
        driver: Entry point name to open. Defaults to ``utg4162a``.

    Returns:
        SignalGeneratorProtocol: The driver instance, before ``connect()``.

    Raises:
        UnknownDriverError: If ``driver`` (or the default) is not advertised.
    """
    driver_class = resolve_driver(driver or DEFAULT_DRIVER)
    factory = cast(DriverFactory, driver_class)
    return factory(host)
