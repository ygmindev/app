import asyncio
import sys

from lib_quant.market import DATASET_SERVICES, collect_dataset


async def _collect_each(names: list[str]) -> list[str]:
    failed: list[str] = []
    for name in names:
        try:
            await collect_dataset(name)
        except Exception:
            failed.append(name)
    return failed


def main(argv: list[str] | None = None) -> int:
    names = argv or list(DATASET_SERVICES)
    unknown = [name for name in names if name not in DATASET_SERVICES]
    if unknown:
        available = ", ".join(DATASET_SERVICES)
        raise SystemExit(f"unknown datasets: {', '.join(unknown)} (available: {available})")
    return 1 if asyncio.run(_collect_each(names)) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
