# Tasks

## 1. time

- [x] 1.1 Add `poop/types/time_.py` (design 1, 2, 4, 5) and wire its functions and constants into `Time`, with `_two_sided` for `strftime` and `tzname` (design 3); `timetuple` and `utctimetuple` answer `struct_time`. Teach `no_import` the `time` sentence. Test every scenario of the three delta specs in `tests/test_types/test_time.py`, `tests/test_types/test_datetime.py` and `tests/test_validators/test_no_import.py`, and add `struct_time` and `ClockInfo` to `tests/test_python_attributes.py` and `tests/test_no_python_wording.py`. Write ADR 180. Update `AGENTS.md`, `README.md` and `MIGRATION.md`; run every snippet added. Verify: `uv run pytest tests/test_types/test_time.py tests/test_types/test_datetime.py tests/test_validators/test_no_import.py tests/test_no_python_wording.py tests/test_python_attributes.py` exits 0.

## 2. Integration

- [x] 2.1 Run the full gate: `uv run pytest` (95% floor), `uv run ruff check`, `uv run ruff format --check`, `uv run ty check poop/ tests/`. Verify: each command exits 0.
