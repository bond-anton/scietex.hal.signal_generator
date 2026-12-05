"""The transport factory keeps driver construction declarative."""

import pytest

from scietex.hal.signal_generator.transport import (
    SocketTransport,
    VisaTransport,
    Vxi11Transport,
    open_transport,
)


def test_vxi11_is_the_default_shape() -> None:
    assert isinstance(open_transport("vxi11", "192.0.2.10"), Vxi11Transport)


def test_socket_takes_the_port() -> None:
    assert isinstance(
        open_transport("socket", "192.0.2.10", port=5026), SocketTransport
    )


def test_visa_expands_a_bare_host() -> None:
    assert isinstance(open_transport("visa", "192.0.2.10"), VisaTransport)


def test_visa_accepts_a_full_resource_name() -> None:
    assert isinstance(
        open_transport("visa", "TCPIP0::192.0.2.10::INSTR"), VisaTransport
    )


def test_unknown_kind_is_rejected() -> None:
    with pytest.raises(ValueError, match="unknown transport"):
        open_transport("serial", "192.0.2.10")
