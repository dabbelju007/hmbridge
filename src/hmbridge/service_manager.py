from __future__ import annotations

import logging

from hmbridge.service import Service

log = logging.getLogger(__name__)


class ServiceManager:
    """Registers services and controls their lifecycle."""

    def __init__(self) -> None:
        self._services: list[Service] = []

    @property
    def services(self) -> tuple[Service, ...]:
        return tuple(self._services)

    def register(self, service: Service) -> None:
        if service in self._services:
            raise ValueError(f"Service {service.name!r} is already registered")

        if any(existing.name == service.name for existing in self._services):
            raise ValueError(f"A service named {service.name!r} is already registered")

        self._services.append(service)

    async def start_all(self) -> None:
        started_services: list[Service] = []

        for service in self._services:
            log.info("Starting service %s", service.name)

            try:
                await service.start()
            except BaseException:
                log.exception("Failed to start service %s", service.name)
                await self._rollback(started_services)
                raise

            started_services.append(service)
            log.info("Service %s started", service.name)

    async def stop_all(self) -> None:
        errors: list[Exception] = []

        for service in reversed(self._services):
            log.info("Stopping service %s", service.name)

            try:
                await service.stop()
            except Exception as exc:
                errors.append(exc)
                log.exception("Failed to stop service %s", service.name)
            else:
                log.info("Service %s stopped", service.name)

        if errors:
            raise ExceptionGroup("One or more services failed to stop", errors)

    async def _rollback(self, services: list[Service]) -> None:
        for service in reversed(services):
            try:
                log.info("Rolling back service %s", service.name)
                await service.stop()
            except Exception:
                log.exception("Failed to roll back service %s", service.name)
