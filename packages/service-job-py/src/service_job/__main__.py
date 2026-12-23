import argparse
import asyncio
import sys

from service_job.data.constants import JobCadence
from service_job.data.data_jobs import select_data_jobs
from service_job.data.utils.run_data_jobs import run_data_jobs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="service_job", description="Collect and store datasets.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--jobs", help="comma-separated job names")
    group.add_argument("--cadence", choices=[cadence.value for cadence in JobCadence])
    args = parser.parse_args(argv)

    names = [name.strip() for name in (args.jobs or "").split(",") if name.strip()]
    if args.jobs is not None and not names:
        parser.error("--jobs needs at least one job name")
    try:
        jobs = select_data_jobs(names, cadence=args.cadence)
    except ValueError as exc:
        parser.error(str(exc))
    return 0 if asyncio.run(run_data_jobs(jobs)) else 1


if __name__ == "__main__":
    sys.exit(main())
