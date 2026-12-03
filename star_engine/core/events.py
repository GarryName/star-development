from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EngineEvent:
    kind: str
    native_event: object
