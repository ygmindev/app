from datetime import UTC, datetime, timedelta

from lib_model.core.utils.entity.entity import Entity


def test_created_defaults_to_aware_utc() -> None:
    before = datetime.now(UTC)
    created = Entity().created

    assert created.utcoffset() == timedelta(0)
    assert before <= created <= datetime.now(UTC)
