from __future__ import annotations

import asyncio
import inspect
import logging
from collections.abc import Awaitable, Callable
import aiomqtt
from hmbridge.config import MQTTConfig
from hmbridge.mqtt.message import MQTTMessage

log = logging.getLogger(__name__)
Handler = Callable[[MQTTMessage], Awaitable[None] | None]


class MQTTService:
    def __init__(self, config: MQTTConfig) -> None:
        self.config = config
        self.subscriptions: list[tuple[str, int]] = []
        self.handlers: list[Handler] = []
        self.client: aiomqtt.Client | None = None
        self.connected = False

    def add_subscription(self, topic: str, qos: int = 0) -> None:
        if (topic, qos) not in self.subscriptions:
            self.subscriptions.append((topic, qos))

    def add_message_handler(self, handler: Handler) -> None:
        self.handlers.append(handler)

    async def publish(
        self, topic: str, payload: str | bytes, qos: int = 0, retain: bool = False
    ) -> None:
        if not self.client or not self.connected:
            raise RuntimeError("MQTT client is not connected")
        await self.client.publish(topic, payload=payload, qos=qos, retain=retain)

    async def run(self) -> None:
        delay = self.config.reconnect_min_seconds
        while True:
            try:
                async with aiomqtt.Client(
                    hostname=self.config.host,
                    port=self.config.port,
                    username=self.config.username,
                    password=self.config.password,
                    identifier=self.config.client_id,
                    keepalive=self.config.keepalive,
                ) as client:
                    self.client = client
                    self.connected = True
                    delay = self.config.reconnect_min_seconds
                    log.info("Connected to MQTT broker %s:%s", self.config.host, self.config.port)
                    for topic, qos in self.subscriptions:
                        await client.subscribe(topic, qos=qos)
                        log.info("Subscribed to %s", topic)
                    async for msg in client.messages:
                        wrapped = MQTTMessage(
                            str(msg.topic), bytes(msg.payload), int(msg.qos), bool(msg.retain)
                        )
                        for handler in tuple(self.handlers):
                            try:
                                result = handler(wrapped)
                                if inspect.isawaitable(result):
                                    await result
                            except Exception:
                                log.exception("MQTT handler failed for %s", wrapped.topic)
            except asyncio.CancelledError:
                raise
            except aiomqtt.MqttError as exc:
                self.connected = False
                self.client = None
                log.warning("MQTT error: %s; retry in %.1fs", exc, delay)
                await asyncio.sleep(delay)
                delay = min(delay * 2, self.config.reconnect_max_seconds)
