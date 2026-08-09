"""Tavern Orchestrator — thin standalone coordinator for the tavern vertical
slice. Routes formal intentions in; routes discrete outcome events out.
Owns no pure state, no physical/ITS/lore-fact state. Engines remain separate.
"""

from .interfaces import (
    TRAVELER_AGENT_ID,
    GMWorldStateEngine,
    Intention,
    LivingEngine,
    OutcomeEvent,
    PlayerSink,
)
from .orchestrator import OrchestratorContractError, RoutedCycle, TavernOrchestrator

__all__ = [
    "TavernOrchestrator",
    "RoutedCycle",
    "OrchestratorContractError",
    "GMWorldStateEngine",
    "LivingEngine",
    "PlayerSink",
    "Intention",
    "OutcomeEvent",
    "TRAVELER_AGENT_ID",
]

__version__ = "0.1.0"
