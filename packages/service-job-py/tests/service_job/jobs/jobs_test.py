import re
from pathlib import Path

import pytest
from service_job.__main__ import main
from service_job.jobs import JOBS, select_jobs

JOB_CONFIG = Path(__file__).parents[4] / "lib-config-js/src/jobs/jobs.ts"


# `jobSync.spec.ts` has the same check, since CI only runs the tests of the language that changed
def test_registered_jobs_match_the_schedule_config() -> None:
    pattern = re.compile(r"app: 'service_job',.*?name: '([^']+)'", re.DOTALL)
    scheduled = pattern.findall(JOB_CONFIG.read_text())
    assert sorted(scheduled) == sorted(job.name for job in JOBS)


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
