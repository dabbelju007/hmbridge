from __future__ import annotations

import asyncio
import inspect
import logging
from collections.abc import Awaitable, Callable

import aiomqtt

from hmbridge.config import MQTTConfig
from hmbridge.mqtt.message import MQTTMessage
from hmbridge.service import Service

log = logging.getLogger(__name__)

Handler = Callable[[MQTTMessage], Awaitable[None] | None]


class MQTTService(Service):
    def __init__(self, config: MQTTConfig) -> None:
        super().__init__("mqtt")

        self.config = config
        self.subscriptions: list[tuple[str, int]] = []
        self.handlers: list[Handler] = []
        self.client: aiomqtt.Client | None = None
        self.connected = False

        self._task: asyncio.Task[None] | None = None

    def add_subscription(self, topic: str, qos: int = 0) -> None:
        if (topic, qos) not in self.subscriptions:
            self.subscriptions.append((topic, qos))

    def add_message_handler(self, handler: Handler) -> None:
        if handler not in self.handlers:
            self.handlers.append(handler)

    async def publish(
        self,
        topic: str,
        payload: str | bytes,
        qos: int = 0,
        retain: bool = False,
    ) -> None:
        if not self.client or not self.connected:
            raise RuntimeError("MQTT client is not connected")

        await self.client.publish(
            topic,
            payload=payload,
            qos=qos,
            retain=retain,
        )

    async def _start(self) -> None:
        if self._task and not self._task.done():
            return

        self._task = asyncio.create_task(
            self.run(),
            name="hmbridge-mqtt",
        )
        self._task.add_done_callback(self._on_task_finished)

    async def _stop(self) -> None:
        task = self._task
        self._task = None

        if task and not task.done():
            task.cancel()

            try:
                await task
            except asyncio.CancelledError:
                pass

        self.connected = False
        self.client = None

    def _on_task_finished(self, task: asyncio.Task[None]) -> None:
        if task.cancelled():
            return

        try:
            exc = task.exception()
        except asyncio.CancelledError:
            return

        if exc is None:
            log.warning("MQTT service task stopped unexpectedly")
            return

        self.mark_failed(exc)
        log.error(
            "MQTT service task failed",
            exc_info=(type(exc), exc, exc.__traceback__),
        )

    async def run(self) -> None:
        delay = self.config.reconnect_min_seconds

        try:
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

                        log.info(
                            "Connected to MQTT broker %s:%s",
                            self.config.host,
                            self.config.port,
                        )

                        for topic, qos in self.subscriptions:
                            await client.subscribe(topic, qos=qos)
                            log.info("Subscribed to %s with QoS %s", topic, qos)

                        async for msg in client.messages:
                            wrapped = MQTTMessage(
                                topic=str(msg.topic),
                                payload=bytes(msg.payload),
                                qos=int(msg.qos),
                                retain=bool(msg.retain),
                            )
                            await self._dispatch_message(wrapped)

                except asyncio.CancelledError:
                    raise

                except aiomqtt.MqttError as exc:
                    self.connected = False
                    self.client = None

                    log.warning(
                        "MQTT error: %s; retry in %.1fs",
                        exc,
                        delay,
                    )

                    await asyncio.sleep(delay)
                    delay = min(
                        delay * 2,
                        self.config.reconnect_max_seconds,
                    )
        finally:
            self.connected = False
            self.client = None

    async def _dispatch_message(self, message: MQTTMessage) -> None:
        for handler in tuple(self.handlers):
            try:
                result = handler(message)

                if inspect.isawaitable(result):
                    await result

            except Exception:
                log.exception(
                    "MQTT handler failed for %s",
                    message.topic,
                )
