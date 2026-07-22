from __future__ import annotations

import logging
from hmbridge.config import BridgeConfig
from hmbridge.mqtt.client import MQTTService
from hmbridge.mqtt.message import MQTTMessage

log = logging.getLogger(__name__)


class HMBridgeApplication:
    def __init__(self, config: BridgeConfig) -> None:
        self.config = config
        self.mqtt = MQTTService(config.mqtt)

    async def run(self) -> None:
        log.info("Starting %s", self.config.app.name)
        self.mqtt.add_message_handler(self._log_message)
        for sub in self.config.subscriptions:
            self.mqtt.add_subscription(sub.topic, sub.qos)
        await self.mqtt.run()

    async def _log_message(self, message: MQTTMessage) -> None:
        log.info(
            "MQTT topic=%s qos=%s retained=%s payload=%s",
            message.topic,
            message.qos,
            message.retain,
            message.text(errors="replace"),
        )
