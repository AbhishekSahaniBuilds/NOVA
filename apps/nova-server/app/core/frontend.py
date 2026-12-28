from dataclasses import dataclass
from enum import Enum


class FrontendIdentifier(str, Enum):
    WEB = "web"
    DESKTOP = "desktop"


class FrontendCapability(str, Enum):
    CONTROL_MODE = "control_mode"


FRONTEND_CAPABILITIES: dict[
    FrontendIdentifier,
    frozenset[FrontendCapability],
] = {
    FrontendIdentifier.WEB: frozenset(),
    FrontendIdentifier.DESKTOP: frozenset(
        {
            FrontendCapability.CONTROL_MODE,
        }
    ),
}


@dataclass(frozen=True)
class FrontendContext:
    identifier: FrontendIdentifier
    capabilities: frozenset[FrontendCapability]

    def supports(self, capability: FrontendCapability) -> bool:
        return capability in self.capabilities
