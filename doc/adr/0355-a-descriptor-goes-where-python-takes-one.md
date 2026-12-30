# 355. A descriptor goes where Python takes one

Date: 2026-12-30

## Status

Accepted

Amends [127. Glob is an injected class mirroring the glob module](0127-glob-is-an-injected-class-mirroring-the-glob-module.md)

Amends [154. Shutil is an injected class mirroring the shutil module](0154-shutil-is-an-injected-class-mirroring-the-shutil-module.md)

Amends [195. Os is an injected class mirroring files, directories and the environment](0195-os-is-an-injected-class-mirroring-files-directories-and-the-environment.md)

Amends [204. Mmap maps a file opened as bytes](0204-mmap-maps-a-file-opened-as-bytes.md)

Amends [228. Signal runs a block when a signal arrives](0228-signal-runs-a-block-when-a-signal-arrives.md)

Amends [229. Multiprocessing runs a block in a forked process](0229-multiprocessing-runs-a-block-in-a-forked-process.md)

Amends [245. The thread and descriptor reasons no longer hold](0245-the-thread-and-descriptor-reasons-no-longer-hold.md)

## Context

Six ADRs left names out because a POOP program held no file descriptor. ADR 245 found that reason untrue, since `Os.open`, `Os.pipe` and `Tempfile.mkstemp` hand one out, and left the names as gaps that a later ADR may fill. ADR 286 then made a place where a mirror refuses what Python's module takes a bug. The project owner asked for the gaps to be filled, starting with a file's `fileno`.

## Decision

A descriptor is an `int`, answered where Python answers one and taken where Python takes one.

- A `File` answers `fileno`, and so does a response of `Urllib.request`. A stream in memory raises `Io.UnsupportedOperation`, and a closed file `ValueError`, as in Python.
- `Mmap.mmap` takes a descriptor. It still takes a `File` opened as bytes, which Python's does not: programs written since ADR 204 pass one, and it says what is mapped.
- `Signal` holds `set_wakeup_fd` and `pidfd_send_signal`, and with them every public name of `signal`.
- A `Multiprocessing` connection answers `fileno` and `recv_bytes_into`, and a process its `sentinel`.
- `Glob.glob` and `iglob`, `Shutil.rmtree` and `chown`, and `Os.mkdir`, `remove`, `rename` and `open` take Python's `dir_fd`, `src_dir_fd` and `dst_dir_fd`.
- `Os.path` answers `sameopenfile` and `samestat`. `exists`, `isfile`, `isdir`, `samefile`, `getsize` and the three times take a descriptor in place of a path, and so does `Os.listdir`.
- `Select` watches, and `Subprocess` redirects to, any POOP object that answers `fileno`: a connection, a socket or a server, besides an object of the program's own class.

Left out still, for reasons that have nothing to do with descriptors: `mmap`'s `flags`, `prot` and `trackfd` (ADR 204), and `rmtree`'s `onerror` and `onexc`, which hand a block one of `os`'s native functions (ADR 154).

## Consequences

- A descriptor read off a `File` is the file's. Closing it with `Os.close` leaves the `File` open over nothing, as in Python.
- An `Mmap.mmap(5, 4)` that POOP refused as a `TypeError` is now an `OSError`, `Bad file descriptor`, when 5 is no open descriptor.
- `tests/test_python_parity.py` runs a program for each of these in both languages.
