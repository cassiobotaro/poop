# Proposal

## Why

`Unittest` runs a program's tests, and a test has nothing to stand for what it
must not reach. The project owner asked for `unittest.mock`, third of the four
deliveries chosen from the survey of the modules POOP does not mirror.

## What Changes

- **`Unittest.mock`**: the seven mocks, `create_autospec`, `mock_open`, `seal`,
  `call`, `sentinel`, `ANY` and `DEFAULT`.
- **`Unittest.mock.patch`**, which may replace a message of a mirrored module.
- **New ADRs 362 and 363**, which amend ADRs 196 and 254.
- **Docs**: `MIGRATION.md` and `doc/stdlib.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities
- `unittest-type`: `Unittest.mock`.

## Impact

- Code: `poop/types/unittest_mock.py`, `unittest_patch.py`, `unittest_.py`,
  `sys_.py`, `exceptions.py`, `_scope.py` and `_live.py`.
- Tests: `tests/test_types/test_unittest_mock.py`, and three programs run in
  both languages in `tests/test_python_parity.py`.

## Out of scope

- `FILTER_DIR`, a setting Python reads off the module.
- A `PropertyMock` written on `type(m)`.
