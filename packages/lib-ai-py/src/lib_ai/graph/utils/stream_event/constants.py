from enum import StrEnum


class StreamEventType(StrEnum):
    STATUS = "status"
    PROGRESS = "progress"
    EVENT = "event"
    DELTA = "delta"
    ERROR = "error"


class StreamPhase(StrEnum):
    STARTED = "started"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
