from pathlib import Path

import pytest

from hmbridge.config import ConfigError, load_config


def test_minimal(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    path.write_text(
        "mqtt:\n"
        "  host: mqtt.local\n",
        encoding="utf-8",
    )

    config = load_config(path)

    assert config.mqtt.host == "mqtt.local"
    assert config.mqtt.port == 1883


def test_env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MQPASS", "secret")

    path = tmp_path / "config.yaml"
    path.write_text(
        "mqtt:\n"
        "  host: mqtt.local\n"
        '  password: "${MQPASS}"\n',
        encoding="utf-8",
    )

    assert load_config(path).mqtt.password == "secret"


def test_invalid_qos(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    path.write_text(
        "mqtt:\n"
        "  host: mqtt.local\n"
        "subscriptions:\n"
        "  - topic: test/#\n"
        "    qos: 9\n",
        encoding="utf-8",
    )

    with pytest.raises(ConfigError):
        load_config(path)
