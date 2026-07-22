from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class ConfigError(ValueError):
    pass


_ENV = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-(.*?))?\}")


def _expand(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _expand(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_expand(v) for v in value]
    if not isinstance(value, str):
        return value

    def repl(m: re.Match[str]) -> str:
        name, default = m.group(1), m.group(2)
        if name in os.environ:
            return os.environ[name]
        if default is not None:
            return default
        raise ConfigError(f"Missing environment variable: {name}")

    return _ENV.sub(repl, value)


@dataclass(frozen=True, slots=True)
class AppConfig:
    name: str = "HMBridge"
    log_level: str = "INFO"
    log_file: Path | None = None


@dataclass(frozen=True, slots=True)
class MQTTConfig:
    host: str
    port: int = 1883
    username: str | None = None
    password: str | None = None
    client_id: str = "hmbridge"
    keepalive: int = 60
    reconnect_min_seconds: float = 1.0
    reconnect_max_seconds: float = 30.0


@dataclass(frozen=True, slots=True)
class SubscriptionConfig:
    topic: str
    qos: int = 0


@dataclass(frozen=True, slots=True)
class BridgeConfig:
    app: AppConfig
    mqtt: MQTTConfig
    subscriptions: tuple[SubscriptionConfig, ...]
    plugins: tuple[dict[str, Any], ...]


def load_config(path: Path) -> BridgeConfig:
    if not path.exists():
        raise ConfigError(f"File not found: {path}")
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        raise ConfigError(str(exc)) from exc
    if not isinstance(raw, dict):
        raise ConfigError("YAML root must be an object")
    raw = _expand(raw)
    app_raw = raw.get("app", {})
    mqtt_raw = raw.get("mqtt", {})
    if not isinstance(app_raw, dict) or not isinstance(mqtt_raw, dict):
        raise ConfigError("app and mqtt must be objects")
    host = str(mqtt_raw.get("host", "")).strip()
    if not host:
        raise ConfigError("mqtt.host is required")
    port = int(mqtt_raw.get("port", 1883))
    if not 1 <= port <= 65535:
        raise ConfigError("mqtt.port must be between 1 and 65535")
    app = AppConfig(
        name=str(app_raw.get("name", "HMBridge")),
        log_level=str(app_raw.get("log_level", "INFO")).upper(),
        log_file=Path(app_raw["log_file"]) if app_raw.get("log_file") else None,
    )
    mqtt = MQTTConfig(
        host=host,
        port=port,
        username=str(mqtt_raw["username"]) if mqtt_raw.get("username") else None,
        password=str(mqtt_raw["password"]) if mqtt_raw.get("password") else None,
        client_id=str(mqtt_raw.get("client_id", "hmbridge")),
        keepalive=int(mqtt_raw.get("keepalive", 60)),
        reconnect_min_seconds=float(mqtt_raw.get("reconnect_min_seconds", 1)),
        reconnect_max_seconds=float(mqtt_raw.get("reconnect_max_seconds", 30)),
    )
    subs = []
    for i, item in enumerate(raw.get("subscriptions", [])):
        if not isinstance(item, dict) or not item.get("topic"):
            raise ConfigError(f"subscriptions[{i}] is invalid")
        qos = int(item.get("qos", 0))
        if qos not in (0, 1, 2):
            raise ConfigError(f"subscriptions[{i}].qos must be 0, 1 or 2")
        subs.append(SubscriptionConfig(str(item["topic"]), qos))
    plugins = raw.get("plugins", [])
    if not isinstance(plugins, list) or not all(isinstance(x, dict) for x in plugins):
        raise ConfigError("plugins must be a list of objects")
    return BridgeConfig(app, mqtt, tuple(subs), tuple(plugins))
