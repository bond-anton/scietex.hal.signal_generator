"""UTG4000A family: SCPI command table, capability profiles and driver."""

from .commands import (
    CHANNEL_COMMANDS,
    SYSTEM_COMMANDS,
    CommandSpec,
    channel_query,
    channel_write,
    system_command,
)
from .driver import UTG4162A, UTG4000AFamily
from .models import (
    MODEL_LIMITS,
    UTG4162A_CAPABILITIES,
    ModelLimits,
    build_capabilities,
)

__all__ = [
    "CHANNEL_COMMANDS",
    "MODEL_LIMITS",
    "SYSTEM_COMMANDS",
    "UTG4000AFamily",
    "UTG4162A",
    "UTG4162A_CAPABILITIES",
    "CommandSpec",
    "ModelLimits",
    "build_capabilities",
    "channel_query",
    "channel_write",
    "system_command",
]
