# 302. Text a file cannot code is a UnicodeError

Date: 2026-12-24

## Status

Accepted

Amends [214. Text is coded in every encoding Python has](0214-text-is-coded-in-every-encoding-python-has.md)

## Context

`"é".encode("ascii")` raises `UnicodeEncodeError`, caught as in Python. The same failure from a file came out as a plain `ValueError`: `Path.read_text`, `write_text` and `open`, `Io.TextIOWrapper`, `Subprocess`'s text mode, `Configparser.read`, `Tomllib.load` and `Csv.reader` each reworded a native `ValueError` as POOP's, and a `UnicodeError` is one. `except_(UnicodeDecodeError, …)` around a read never ran.

## Decision

A `UnicodeError` a native call raises goes on as it is, with its class and its sentence. Every other native `ValueError` is still raised as POOP's.

## Consequences

- A program that catches `UnicodeDecodeError` to try another encoding runs unchanged.
- `except_(ValueError, …)` still catches it, as in Python.
