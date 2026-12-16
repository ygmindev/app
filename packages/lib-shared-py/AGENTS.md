# Python Conventions (`packages/*-py`)

- **Runtime & tooling**: Python `3.13` (`.python-version`), `uv` workspace, and `ruff` configured centrally in root `pyproject.toml`. Run all commands via `uv run` or `pnpm run run lintPython` / `testPython`.
- **Models**: Inherit data models from `lib_shared.core.utils.base_model.base_model.BaseModel` and use `Field` / `PrivateField` wrappers from `lib_shared.core.utils.*`.
- **Typing**: Use PEP 695 generic syntax (`class Foo[TParams: BaseModel]:`) and modern union types (`float | None`). Avoid legacy `TypeVar` / `Optional` boilerplate.
- **Layout**: One public symbol per `<name>/<name>.py` plus a re-exporting `__init__.py`; keep its types/protocols/models in the same file (no `<name>_models.py`) and constants in `constants.py`. Related symbols may share a folder. Mirror unit tests under `tests/.../<name>_test.py`.
- **Testing**: Run `pnpm run run testPython --app=<pkg-py> --include=<path> --no-interactive` or `uv run pytest <path>`.
