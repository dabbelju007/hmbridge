from __future__ import annotations

import pytest

from hmbridge.service import Service, ServiceState
from hmbridge.service_manager import ServiceManager


class RecordingService(Service):
    def __init__(
        self,
        name: str,
        events: list[str],
        *,
        fail_start: bool = False,
        fail_stop: bool = False,
    ) -> None:
        super().__init__(name)
        self.events = events
        self.fail_start = fail_start
        self.fail_stop = fail_stop

    async def _start(self) -> None:
        self.events.append(f"start:{self.name}")

        if self.fail_start:
            raise RuntimeError(f"{self.name} start failed")

    async def _stop(self) -> None:
        self.events.append(f"stop:{self.name}")

        if self.fail_stop:
            raise RuntimeError(f"{self.name} stop failed")


@pytest.mark.asyncio
async def test_services_start_in_registration_order() -> None:
    events: list[str] = []
    manager = ServiceManager()

    first = RecordingService("first", events)
    second = RecordingService("second", events)

    manager.register(first)
    manager.register(second)

    await manager.start_all()

    assert events == [
        "start:first",
        "start:second",
    ]
    assert first.state is ServiceState.RUNNING
    assert second.state is ServiceState.RUNNING


@pytest.mark.asyncio
async def test_services_stop_in_reverse_order() -> None:
    events: list[str] = []
    manager = ServiceManager()

    first = RecordingService("first", events)
    second = RecordingService("second", events)

    manager.register(first)
    manager.register(second)

    await manager.start_all()
    events.clear()

    await manager.stop_all()

    assert events == [
        "stop:second",
        "stop:first",
    ]
    assert first.state is ServiceState.STOPPED
    assert second.state is ServiceState.STOPPED


@pytest.mark.asyncio
async def test_start_failure_rolls_back_started_services() -> None:
    events: list[str] = []
    manager = ServiceManager()

    first = RecordingService("first", events)
    second = RecordingService("second", events, fail_start=True)

    manager.register(first)
    manager.register(second)

    with pytest.raises(RuntimeError, match="second start failed"):
        await manager.start_all()

    assert events == [
        "start:first",
        "start:second",
        "stop:first",
    ]
    assert first.state is ServiceState.STOPPED
    assert second.state is ServiceState.FAILED


def test_duplicate_service_name_is_rejected() -> None:
    events: list[str] = []
    manager = ServiceManager()

    manager.register(RecordingService("mqtt", events))

    with pytest.raises(ValueError, match="already registered"):
        manager.register(RecordingService("mqtt", events))
