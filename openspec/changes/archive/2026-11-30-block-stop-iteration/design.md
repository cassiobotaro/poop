# Design

## Context

See `proposal.md`, *Why*, for the failure. What shapes the fix:

- The four methods live in `_IterableMixin` (`poop/types/_iterable_mixin.py`)
  and are overridden nowhere, except `find` on `Str`, `Bytes` and `ByteArray`,
  where it is CPython's substring search and takes no block.
- Each hands the block to a native consumer. `do` drains
  `deque(map(block, items), maxlen=0)`, `all` and `any` call the builtin over
  `map(block, items)`, and `find` calls `next` on a generator expression.
  `map.__next__` lets the block's `StopIteration` out as its own, and the
  consumer reads it as exhaustion. A generator expression turns it into
  `RuntimeError: generator raised StopIteration` (PEP 479).
- A POOP `StopIteration` is a real subclass of the native one, which is why
  the native consumers read it at all, and why `except_(StopIteration, h)`
  matches either.
- `reduce`, `sorted`, `min`, `max` and `while_true` call the block from a
  frame that is not an iterator's `__next__`, so the exception passes through
  them untouched.
- `do` also rewords a native `RuntimeError` raised during the walk, for a
  collection mutated mid-iteration (ADR 44). That handler stays as it is.

## Goals / Non-Goals

**Goals:**

- A block's `StopIteration` is never read as the end of the collection by
  `do`, `all`, `any` or `find`.
- One rule a reader can state for every message that sends a block to each
  element.
- No extra Python frame per element: one message send is already six frames
  (ADR 61), and `do` is the substitute for every `for` loop.

**Non-Goals:**

- Changing what `Map` and `Filter` answer (ADR 23).
- Rewording the mutation `RuntimeError` in `all`, `any`, `find` or `reduce`
  (`proposal.md`, *Out of scope*).

## Decisions

### 1. The exception leaves as itself — ADR 82

ADR 82, written in the same commit as the code, records the decision and its
alternative. In one line: a block's `StopIteration` leaves an eager message
as the `StopIteration` it is, and only the lazy views, which are generators
and cannot let it through, answer ADR 23's `RuntimeError`.

The alternative the ADR weighs is to give these four messages the views'
sentence, `a block ran off the end of an iterator — ask #has_next before
#next`. What this change found against it, for the ADR to draw on:

- `reduce`, `sorted`, `min`, `max` and `while_true` already let the exception
  through. Rewording four messages would leave the eager family split in two;
  letting it through makes the family whole without touching the other five.
- CPython's `for` lets a `StopIteration` raised in its body propagate, and
  `do` is `for`'s substitute.
- The exception already carries the better sentence. `it.next()` raises
  `list_iterator is exhausted — send #next with a default, or ask #has_next`,
  which names the iterator; the views' sentence names none.
- A program that wants to handle a dry iterator writes
  `except_(StopIteration, handler)` for the failure it actually had.
- It is the cheaper spelling (*Measurements*).

### 2. Each method walks with a plain `for` loop in its own frame

The block is called from the method's frame, so nothing between the block and
the caller interprets its `StopIteration`:

- `do`: `for item in self._iter_items(): block(item)`, inside the existing
  `try` / `except RuntimeError`.
- `all`: answer `false` at the first element whose answer is falsy, `true`
  after the loop. `any` is the mirror.
- `find`: answer the first element whose answer is truthy, the default after
  the loop.

The source's own exhaustion ends the `for` normally and is never raised, so a
`StopIteration` that reaches the caller can only be the block's.

Alternatives considered:

- *Wrap the block and keep the native consumers* — `_BlockView._call` around
  each call. It adds a Python frame per element and is the slowest of the
  three (*Measurements*). It also yields the views' `RuntimeError`, which
  decision 1 does not want here.
- *One shared helper that walks and calls* — a generator would reintroduce
  PEP 479, and a callback-taking helper would add the frame back. Four short
  loops in one module need no helper.

### 3. `all` and `any` keep truthiness, not identity

`builtins.all` tests each answer with `bool`. The loops test `not block(item)`
and `block(item)` the same way, so a block answering `1`, `""` or a user
object with `__bool__` reads as it does today.

## Measurements

`bench_walk.py` in this change, one session, best of seven runs, a block that
answers its argument, over a 1000-element list:

| Spelling | ns per element |
|---|---|
| `drain` — native `map` into a `deque`, as `do` stands | 452 |
| `loop` — the plain `for` this change adopts | 485 |
| `guarded` — each element through `_BlockView._call` | 575 |

The loop costs about 35 ns per element, 8% on the cheapest possible block and
less on any block that does work. This is a correctness fix, not a change made
for speed, so ADR 62 asks for no gate; the numbers are recorded so the cost is
a known one. Task 2.2 runs the script again on the final tree.

## Risks / Trade-offs

- [A program that leaned on the silent stop now fails] → It fails with a
  `StopIteration` at the line that sent the block, which is the bug report it
  never got. `proposal.md` marks the change **BREAKING** for that reason. No
  example program is affected; the only example that sends `next` guards it
  with `has_next` inside `while_true`.
- [`do` is 8% slower on an empty block] → Accepted for the fix; the rejected
  spelling costs about 27%.
- [A later refactor puts a native consumer back] → The sweep in
  `tests/test_types/test_iterable_mixin.py` sends the failing block to every
  kind of receiver through all four messages, so `deque(map(...))` returning
  to `do` fails the suite.
- [The mutation rewording in `do` catches the wrong thing] → It catches
  `RuntimeError` only, and `StopIteration` is not one, so the two paths do not
  meet. The spec's last scenario pins the one place they could: a view's own
  `RuntimeError` passing through `do` unreworded.
