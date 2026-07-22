from __future__ import annotations

import asyncio

import pytest

from hmbridge.app import HMBridgeApplication
from hmbridge.config import (
    AppConfig,
    BridgeConfig,
    MQTTConfig,
    SubscriptionConfig,
)
from hmbridge.mqtt.message import MQTTMessage
from hmbridge.service import Service


class FakeMQTTService(Service):
    def __init__(self) -> None:
        super().__init__("mqtt")

        self.subscriptions: list[tuple[str, int]] = []
        self.handlers = []
        self.started = asyncio.Event()
        self.stopped = asyncio.Event()

    def add_subscription(self, topic: str, qos: int = 0) -> None:
        self.subscriptions.append((topic, qos))

    def add_message_handler(self, handler) -> None:
        self.handlers.append(handler)

    async def _start(self) -> None:
        self.started.set()

    async def _stop(self) -> None:
        self.stopped.set()


def create_config() -> BridgeConfig:
    return BridgeConfig(
        app=AppConfig(name="HMBridge Test"),
        mqtt=MQTTConfig(host="localhost"),
        subscriptions=(
            SubscriptionConfig(
                topic="shellies/#",
                qos=1,
            ),
        ),
        plugins=(),
    )


@pytest.mark.asyncio
async def test_application_configures_mqtt() -> None:
    mqtt = FakeMQTTService()

    HMBridgeApplication(
        create_config(),
        mqtt=mqtt,
    )

    assert mqtt.subscriptions == [("shellies/#", 1)]
    assert len(mqtt.handlers) == 1


@pytest.mark.asyncio
async def test_application_runs_until_stop_is_requested() -> None:
    mqtt = FakeMQTTService()
    app = HMBridgeApplication(create_config(), mqtt=mqtt)

    task = asyncio.create_task(app.run())

    await asyncio.wait_for(mqtt.started.wait(), timeout=1)

    app.request_stop()

    await asyncio.wait_for(task, timeout=1)

    assert mqtt.stopped.is_set()


@pytest.mark.asyncio
async def test_application_message_handler_accepts_messages() -> None:
    mqtt = FakeMQTTService()
    app = HMBridgeApplication(create_config(), mqtt=mqtt)

    message = MQTTMessage(
        topic="shellies/test",
        payload=b"42",
        qos=0,
        retain=False,
    )

    await app._log_message(message)
