from pathlib import Path
import pytest
from hmbridge.config import ConfigError, load_config

def test_minimal(tmp_path: Path) -> None:
    p=tmp_path/'config.yaml'; p.write_text('mqtt:\n  host: mqtt.local\n', encoding='utf-8')
    cfg=load_config(p)
    assert cfg.mqtt.host=='mqtt.local'
    assert cfg.mqtt.port==1883

def test_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('MQPASS','secret')
    p=tmp_path/'config.yaml'; p.write_text('mqtt:\n  host: mqtt.local\n  password: "${MQPASS}"\n', encoding='utf-8')
    assert load_config(p).mqtt.password=='secret'

def test_invalid_qos(tmp_path: Path) -> None:
    p=tmp_path/'config.yaml'; p.write_text('mqtt:\n  host: mqtt.local\nsubscriptions:\n  - topic: test/#\n    qos: 9\n', encoding='utf-8')
    with pytest.raises(ConfigError): load_config(p)
