from dataclasses import dataclass
import json
from typing import Any


@dataclass(frozen=True, slots=True)
class MQTTMessage:
    topic: str
    payload: bytes
    qos: int
    retain: bool

    def text(self, encoding: str = "utf-8", errors: str = "strict") -> str:
        return self.payload.decode(encoding, errors=errors)

    def json(self) -> Any:
        return json.loads(self.text())
