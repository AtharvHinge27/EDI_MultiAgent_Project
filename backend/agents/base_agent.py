import abc
import time
from typing import Dict, Any
from backend.models.schemas import AgentOutput


class BaseAgent(abc.ABC):
    """
    Domain-Agnostic Abstract Base Agent.
    Any specialized model (Text, Vision, Document, Audio, Sensor, KYC, etc.)
    inherits from this interface and implements `process()`.
    """

    def __init__(self, agent_id: str, agent_name: str, modality: str):
        self.agent_id = agent_id
        self.agent_name = agent_name
        self.modality = modality

    @abc.abstractmethod
    async def process(self, payload: Dict[str, Any]) -> AgentOutput:
        """
        Execute agent reasoning and return structured AgentOutput.
        """
        pass

    async def execute(self, payload: Dict[str, Any]) -> AgentOutput:
        start_time = time.perf_counter()
        output = await self.process(payload)
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        output.execution_time_ms = elapsed_ms
        return output
