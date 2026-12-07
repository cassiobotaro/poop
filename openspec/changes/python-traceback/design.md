# Design

## Context

`execute` catches the failure, words it with `describe`, and raises an
`ExecutionError` with the deepest program line and the chain as strings
(`describe_chain`). `report` draws `poop: <message>`, the gutter and the
chain lines.

## Goals / Non-Goals

**Goals:** CPython's traceback layout for a run-time failure, with the
program's frames only, POOP's sentences, and the chain in CPython's order.

**Non-Goals:** see `proposal.md`, *Out of scope*.

## Decisions

### 1. The layout is CPython's — ADR 93

ADR 93 records the decision and the alternative (keeping POOP's one-line
report and adding the frames under it).

### 2. The executor collects frames, the renderer formats them

`ExecutionError` carries `frames` (`Frame`: filename, name, positions from
`co_positions` at `tb_lasti`) and `links` (`Link`: cause or context, sentence,
frames). `poop/errors.py` stays free of `rich` and of `traceback`'s
formatting, as ADR 73 requires.

### 3. The program's frames are the ones in its namespace

`frame.f_globals is namespace` selects the module, class bodies, methods and
blocks, and in the REPL the inputs before this one, since the namespace is
the session's. A filename test would miss the earlier inputs and needs no
less code.

### 4. The source comes from the caller

`report` takes the program's source, as now, and optionally a map of other
filenames to their sources, which the REPL fills with its inputs. `linecache`
is not used: it would read the file again and keep it for the process.

### 5. Repeated runs are counted

`_collapsed` finds, at each frame, the shortest run of one to four frames
repeated more than three times, and keeps three. The ADR says why four.

## Risks / Trade-offs

- Every run-time failure prints at least four lines where it printed two. A
  one-frame failure reads `Traceback …`, the `File` line, the source and the
  sentence, which is what CPython prints for the same program.
