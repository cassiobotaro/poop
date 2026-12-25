# Design

The decision is ADR 325. What is specific to this change:

## Measurements

One script in one session, 20 runs of each command (12 for the first row's
before), median, on a 4-core Linux container with Python 3.15.0b4:

| Command | Before | After |
| --- | --- | --- |
| `poop -c None` | 0.478 s | 0.222 s |
| `python -c "import poop.interpreter"` | 0.338 s | 0.099 s |
| `python -c None` | 0.016 s | 0.015 s |

## What depended on every module being loaded

- `NATIVE_TO_POOP`, filled as each module builds its mirrors: `_MIRRORED_IN`.
- `logging.lastResort`, which `logging_` replaces: `async_` and
  `concurrent_futures`, whose natives report through `logging`, import it.
- `default_text_factory`, set by `poop/transformers/sqlite3_.py`: `Sqlite3` is
  injected from there.
- The cloak over the functions a program names (`namedtuple`, `dataclass`,
  `field`), applied where the namespace was built: applied where each is
  defined.
- The hook over `atexit`, which ran before `logging`'s because of the order the
  modules loaded in: registered with the first handler.
- The wait for a program's threads, in `threading_`: moved to
  `_program_threads`.
