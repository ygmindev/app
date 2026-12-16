# Python Conventions (`packages/*-py`)

- **Runtime & tooling**: Python `3.13.12`, `uv` workspace, and `ruff` configured centrally in root `pyproject.toml`. Run all commands via `uv run` or `pnpm run run lintPython` / `testPython`.
- **Models**: Inherit data models from `lib_shared.core.utils.base_model.base_model.BaseModel` and use `Field` / `PrivateField` wrappers from `lib_shared.core.utils.*`.
- **Typing**: Use PEP 695 generic syntax (`class Foo[TParams: BaseModel]:`) and modern union types (`float | None`). Avoid legacy `TypeVar` / `Optional` boilerplate.
- **Folder-per-symbol**: Place `<name>.py`, `<name>_models.py`, and `__init__.py` inside `<name>/`, mirroring unit tests under `tests/.../<name>_test.py`.
- **Testing**: Run `pnpm run run testPython --app=<pkg-py> --include=<path> --no-interactive` or `uv run pytest <path>`.
