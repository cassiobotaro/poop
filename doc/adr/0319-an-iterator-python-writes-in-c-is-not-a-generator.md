# 319. An iterator Python writes in C is not a generator

Date: 2026-12-25

## Status

Accepted

Amends [23. `map` and `filter` answer lazy, one-shot views](0023-map-and-filter-answer-lazy-one-shot-views.md)

## Context

ADR 23 made `Map` and `Filter` generators, and `Enumerate`, `Zip` and most of `Itertools` followed. Python writes the same iterators in C, and a generator answers differently in two ways:

- **Threads.** Two threads that ask one generator at the same time get `ValueError: generator already executing`. Handing out numbers from one `itertools.count()` is a common way to number work across threads, and `Itertools.count()` failed at random in a program that did so.
- **Failures.** A generator that raised is over. Python's `map` keeps its place: when the function fails on the second element, the next `next` answers the third. In POOP it answered `StopIteration`, and the rest of the collection was lost without a word.

## Decision

- Where Python's iterator is written in C, POOP's is built from CPython's own iterators (`map`, `filter`, `starmap`, `zip`), with POOP's wrapping done by the function they call. This covers `map`, `filter`, `enumerate`, `zip`, every iterator of `Itertools`, and those of `Re`, `Struct`, `Csv`, `Sqlite3`, `Elementtree`, `Os.scandir` and a response's lines. `poop/types/_steps.py` holds the plain iterator for a step that is not a function of one element.
- A class of the program walked by index keeps its place too, as Python's own walk does.
- Where Python's iterator is a generator (`Os.walk`, `Difflib`, `Calendar`, `Graphlib`), POOP's stays one.
- The views are built when `map` is sent, as in Python, so `_LazyView` and `_BlockView` are gone. The block still runs only as the view is walked, and a view is still one-shot.
- A block's own `StopIteration` is still reported and never read as the end. `poop/types/_guarded.py` holds the one wrapper that `map`, `filter` and `Itertools` share.

## Consequences

An iterator is shared by threads as Python's is. Free-threaded CPython still refuses a second thread inside one `re.finditer`, and so does POOP. It crashes on a shared `itertools.groupby`, so `Itertools.groupby` and its groups take turns under one lock. A program that handles a block's error and goes on asking gets the remaining elements.

`has_next` parks an element in the view, and the park is not guarded by a lock: threads that share an iterator should ask `next(default)`.
