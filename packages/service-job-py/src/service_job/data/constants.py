from enum import StrEnum


class JobCadence(StrEnum):
    DAILY = "daily"


class JobStatus(StrEnum):
    OK = "ok"
    DEGRADED = "degraded"
    FAILED = "failed"
