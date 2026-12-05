"""Tests for entry point discovery, resolution and construction."""

from __future__ import annotations

import importlib.metadata

import pytest

from scietex.hal.signal_generator import (
    DRIVER_ENTRY_POINT_GROUP,
    UTG4162A,
    SignalGeneratorError,
    UTG4000AFamily,
    discover_drivers,
    driver_for_identity,
    open_signal_generator,
    resolve_driver,
)
from scietex.hal.signal_generator.base.data import DeviceIdentity
from scietex.hal.signal_generator.registry import UnknownDriverError


class FakeEntryPoint:
    """Stand-in for ``importlib.metadata.EntryPoint``."""

    def __init__(self, name: str, value: object = None, error: Exception | None = None):
        self.name = name
        self.value = value
        self._error = error

    def load(self) -> object:
        if self._error is not None:
            raise self._error
        return self.value


class AlphaDriver:
    """A driver class stand-in; discovery only requires ``isinstance(obj, type)``."""

    label = "tests.AlphaDriver"
    display_name = "Alpha Driver"

    def __init__(self, host: str = "127.0.0.1") -> None:
        self.host = host


class BetaDriver:
    label = "tests.BetaDriver"
    display_name = "Beta Driver"


def _patch_entry_points(monkeypatch: pytest.MonkeyPatch, entries: list) -> list[str]:
    """Replace metadata lookup and return the groups that were requested."""
    requested: list[str] = []

    def fake_entry_points(*, group: str):
        requested.append(group)
        return entries

    monkeypatch.setattr(importlib.metadata, "entry_points", fake_entry_points)
    return requested


def test_discover_drivers_sorts_by_entry_point_name(monkeypatch) -> None:
    entries = [
        FakeEntryPoint("zeta", BetaDriver),
        FakeEntryPoint("alpha", AlphaDriver),
    ]
    requested = _patch_entry_points(monkeypatch, entries)

    drivers = discover_drivers()

    assert requested == [DRIVER_ENTRY_POINT_GROUP]
    assert list(drivers) == ["alpha", "zeta"]
    assert drivers["alpha"] is AlphaDriver
    assert drivers["zeta"] is BetaDriver


def test_discover_drivers_reports_a_broken_entry_point_by_name(monkeypatch) -> None:
    entries = [
        FakeEntryPoint("alpha", AlphaDriver),
        FakeEntryPoint("broken", error=RuntimeError("boom")),
    ]
    _patch_entry_points(monkeypatch, entries)

    with pytest.raises(SignalGeneratorError, match="broken") as excinfo:
        discover_drivers()

    assert "boom" in str(excinfo.value)


def test_discover_drivers_rejects_a_non_class_entry_point(monkeypatch) -> None:
    _patch_entry_points(monkeypatch, [FakeEntryPoint("alpha", object())])

    with pytest.raises(TypeError, match="alpha"):
        discover_drivers()


def test_discover_drivers_keeps_one_entry_per_duplicate_name(monkeypatch) -> None:
    entries = [
        FakeEntryPoint("alpha", AlphaDriver),
        FakeEntryPoint("alpha", BetaDriver),
    ]
    _patch_entry_points(monkeypatch, entries)

    drivers = discover_drivers()

    assert list(drivers) == ["alpha"]
    assert drivers["alpha"] is BetaDriver


def test_resolve_driver_is_case_insensitive(monkeypatch) -> None:
    _patch_entry_points(monkeypatch, [FakeEntryPoint("utg4162a", UTG4162A)])

    assert resolve_driver("UTG4162A") is UTG4162A
    assert resolve_driver("UtG4162a") is UTG4162A


def test_resolve_unknown_driver_lists_available_names(monkeypatch) -> None:
    entries = [
        FakeEntryPoint("alpha", AlphaDriver),
        FakeEntryPoint("utg4162a", UTG4162A),
    ]
    _patch_entry_points(monkeypatch, entries)

    with pytest.raises(UnknownDriverError, match="nope") as excinfo:
        resolve_driver("nope")

    assert isinstance(excinfo.value, SignalGeneratorError)
    assert isinstance(excinfo.value, KeyError)
    message = str(excinfo.value)
    assert DRIVER_ENTRY_POINT_GROUP in message
    assert "available: alpha, utg4162a" in message


def test_driver_for_identity_matches_the_exact_model(monkeypatch) -> None:
    entries = [
        FakeEntryPoint("utg4000a", UTG4000AFamily),
        FakeEntryPoint("utg4162a", UTG4162A),
    ]
    _patch_entry_points(monkeypatch, entries)

    identity = DeviceIdentity(model="UTG4162A")

    assert driver_for_identity(identity) is UTG4162A


def test_driver_for_identity_matches_a_family_prefix(monkeypatch) -> None:
    entries = [
        FakeEntryPoint("utg4000a", UTG4000AFamily),
        FakeEntryPoint("utg4162a", UTG4162A),
    ]
    _patch_entry_points(monkeypatch, entries)

    identity = DeviceIdentity(model="utg4000a")

    assert driver_for_identity(identity) is UTG4000AFamily


def test_driver_for_identity_rejects_an_unknown_model(monkeypatch) -> None:
    entries = [
        FakeEntryPoint("utg4000a", UTG4000AFamily),
        FakeEntryPoint("utg4162a", UTG4162A),
    ]
    _patch_entry_points(monkeypatch, entries)

    with pytest.raises(SignalGeneratorError, match="XYZ") as excinfo:
        driver_for_identity(DeviceIdentity(model="XYZ"))

    assert "utg4162a" in str(excinfo.value)


def test_driver_for_identity_requires_a_model(monkeypatch) -> None:
    _patch_entry_points(monkeypatch, [FakeEntryPoint("utg4162a", UTG4162A)])

    with pytest.raises(SignalGeneratorError, match="no model"):
        driver_for_identity(DeviceIdentity())


def test_open_signal_generator_returns_an_unconnected_driver(monkeypatch) -> None:
    _patch_entry_points(monkeypatch, [FakeEntryPoint("utg4162a", UTG4162A)])

    generator = open_signal_generator()

    assert isinstance(generator, UTG4162A)
    assert generator.host == "192.168.0.134"
    assert generator._scpi is None
    assert generator._transport is None


def test_open_signal_generator_accepts_a_host_and_explicit_driver(monkeypatch) -> None:
    _patch_entry_points(monkeypatch, [FakeEntryPoint("utg4162a", UTG4162A)])

    generator = open_signal_generator("10.0.0.5", driver="UTG4162A")

    assert isinstance(generator, UTG4162A)
    assert generator.host == "10.0.0.5"


def test_installed_distribution_declares_the_utg4162a_entry_point() -> None:
    entries = {
        entry_point.name: entry_point
        for entry_point in importlib.metadata.entry_points(
            group=DRIVER_ENTRY_POINT_GROUP
        )
    }

    assert "utg4162a" in entries
    assert entries["utg4162a"].value.endswith(":UTG4162A")
    assert resolve_driver("utg4162a") is UTG4162A
