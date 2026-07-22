from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from enum import Enum, auto


class ServiceState(Enum):
    CREATED = auto()
    STARTING = auto()
    RUNNING = auto()
    STOPPING = auto()
    STOPPED = auto()
    FAILED = auto()


class Service(ABC):
    """Base class for long-running HMBridge services."""

    def __init__(self, name: str) -> None:
        self._name = name
        self._state = ServiceState.CREATED
        self._lifecycle_lock = asyncio.Lock()
        self._failure: BaseException | None = None

    @property
    def name(self) -> str:
        return self._name

    @property
    def state(self) -> ServiceState:
        return self._state

    @property
    def failure(self) -> BaseException | None:
        return self._failure

    async def start(self) -> None:
        """Start the service once.

        Repeated calls while the service is already running are harmless.
        """

        async with self._lifecycle_lock:
            if self._state is ServiceState.RUNNING:
                return

            if self._state in (ServiceState.STARTING, ServiceState.STOPPING):
                raise RuntimeError(
                    f"Service {self.name!r} cannot start while in state {self._state.name}"
                )

            self._state = ServiceState.STARTING
            self._failure = None

            try:
                await self._start()
            except BaseException as exc:
                self._state = ServiceState.FAILED
                self._failure = exc
                raise

            self._state = ServiceState.RUNNING

    async def stop(self) -> None:
        """Stop the service once.

        Repeated calls after the service has stopped are harmless.
        """

        async with self._lifecycle_lock:
            if self._state in (ServiceState.CREATED, ServiceState.STOPPED):
                return

            if self._state is ServiceState.STOPPING:
                return

            self._state = ServiceState.STOPPING

            try:
                await self._stop()
            except BaseException as exc:
                self._state = ServiceState.FAILED
                self._failure = exc
                raise

            self._state = ServiceState.STOPPED

    def mark_failed(self, exc: BaseException) -> None:
        """Mark a running service as failed because of a background error."""

        self._failure = exc
        self._state = ServiceState.FAILED

    @abstractmethod
    async def _start(self) -> None:
        """Perform the service-specific startup."""

    @abstractmethod
    async def _stop(self) -> None:
        """Perform the service-specific shutdown."""
