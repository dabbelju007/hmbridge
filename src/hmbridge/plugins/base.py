from abc import ABC, abstractmethod
from typing import Any
from hmbridge.mqtt.client import MQTTService


class Plugin(ABC):
    @abstractmethod
    async def start(self, config: dict[str, Any], mqtt: MQTTService) -> None: ...
    @abstractmethod
    async def stop(self) -> None: ...
