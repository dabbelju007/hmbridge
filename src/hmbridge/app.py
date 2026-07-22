from __future__ import annotations

import asyncio
import logging

from hmbridge.config import BridgeConfig
from hmbridge.mqtt.client import MQTTService
from hmbridge.mqtt.message import MQTTMessage
from hmbridge.service_manager import ServiceManager

log = logging.getLogger(__name__)


class HMBridgeApplication:
    def __init__(
        self,
        config: BridgeConfig,
        *,
        mqtt: MQTTService | None = None,
        service_manager: ServiceManager | None = None,
    ) -> None:
        self.config = config
        self.mqtt = mqtt or MQTTService(config.mqtt)
        self.services = service_manager or ServiceManager()

        self._stop_event = asyncio.Event()
        self._started = False

        self.mqtt.add_message_handler(self._log_message)

        for subscription in self.config.subscriptions:
            self.mqtt.add_subscription(
                subscription.topic,
                subscription.qos,
            )

        self.services.register(self.mqtt)

    async def start(self) -> None:
        if self._started:
            return

        log.info("Starting %s", self.config.app.name)
        await self.services.start_all()

        self._started = True
        log.info("%s started", self.config.app.name)

    async def stop(self) -> None:
        if not self._started:
            return

        log.info("Stopping %s", self.config.app.name)

        try:
            await self.services.stop_all()
        finally:
            self._started = False

        log.info("%s stopped", self.config.app.name)

    def request_stop(self) -> None:
        self._stop_event.set()

    async def run(self) -> None:
        await self.start()

        try:
            await self._stop_event.wait()
        finally:
            await self.stop()

    async def _log_message(self, message: MQTTMessage) -> None:
        log.info(
            "MQTT topic=%s qos=%s retained=%s payload=%s",
            message.topic,
            message.qos,
            message.retain,
            message.text(errors="replace"),
        )
