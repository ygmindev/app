import argparse
import asyncio
import sys

from service_job.core.utils.run_jobs import run_jobs
from service_job.jobs import select_jobs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="service_job", description="Run registered jobs.")
    parser.add_argument("--jobs", required=True, help="comma-separated job names")
    args = parser.parse_args(argv)

    names = [name.strip() for name in args.jobs.split(",") if name.strip()]
    if not names:
        parser.error("--jobs needs at least one job name")
    try:
        jobs = select_jobs(names)
    except ValueError as exc:
        parser.error(str(exc))
    return 0 if asyncio.run(run_jobs(jobs)) else 1


if __name__ == "__main__":
    sys.exit(main())
