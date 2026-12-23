import pytest
from service_job.__main__ import main
from service_job.jobs import JOBS, select_jobs


def test_select_jobs() -> None:
    names = [job.name for job in JOBS]
    assert len(names) == len(set(names))
    assert [job.name for job in select_jobs(["sofr", "sofr"])] == ["sofr"]
    with pytest.raises(ValueError, match="unknown jobs: nope"):
        select_jobs(["nope"])


@pytest.mark.parametrize("argv", [[], ["--jobs=nope"], ["--jobs=,"]])
def test_cli_rejects_invalid_selection(argv: list[str]) -> None:
    with pytest.raises(SystemExit) as error:
        main(argv)
    assert error.value.code == 2
