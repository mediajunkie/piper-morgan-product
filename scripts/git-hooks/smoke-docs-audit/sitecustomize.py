"""Record what the pre-push smoke reads under docs/ (CIO, 2026-12-05; Lead 01M93PGTPJ).

The pre-push hook puts this directory first on PYTHONPATH for its smoke run only, with
PIPER_SMOKE_DOCS_OUT set. Python loads it at startup in the pytest process and in every Python
child process the tests start, since children inherit the environment. It adds an audit hook
(PEP 578) that writes each file opened, and each directory listed, under <root>/docs/ but outside
the kept prefixes, one repo-relative path per line, to PIPER_SMOKE_DOCS_OUT.

Why: the smoke's remembered pass may leave docs/ out of its key, except the kept prefixes
(docs/internal/architecture/current/, which scripts/inversion_phase3_deletion_gate.py reads under
a smoke test). Arch's rule (2026-11-16): a check is skipped on a hit only if everything it reads
is in the key. A name search can't prove that; the deletion gate builds its paths with `/` and
no `docs/` string appears in any smoke test. So the run reports what it read, and the hook
records a docs-free pass only when the report is empty.

Known limits, stated in the hook's header too: reads by a non-Python child (git, bash) are not
seen; nor are reads by a Python child started with -S, -I or -E, or with an env that leaves out
PYTHONPATH; and a bare existence check (os.stat, Path.exists) is not an audited event.

If a read can't be written down, the run is made ineligible (Lead 01M93R1CZ9): the out file is
removed and a "<out>.failed" marker is written, and the hook records only the plain pass.

This file shadows any other sitecustomize on sys.path (Homebrew's Python ships one), so it runs
the next one it finds after installing the hook.
"""

import importlib.util
import os
import sys

_OUT = os.environ.get("PIPER_SMOKE_DOCS_OUT", "")
_ROOT = os.path.realpath(os.environ.get("PIPER_SMOKE_DOCS_ROOT", "") or ".")
_DOCS = _ROOT + os.sep + "docs"
_KEPT = tuple(
    _ROOT + os.sep + p.strip("/") + os.sep
    for p in os.environ.get("PIPER_SMOKE_DOCS_KEPT", "").split(":")
    if p.strip("/")
)
_HERE = os.path.dirname(os.path.abspath(__file__))


def _outside_kept(path):
    try:
        p = os.path.realpath(os.fsdecode(path))
    except (TypeError, ValueError, OSError):
        return None
    if p != _DOCS and not p.startswith(_DOCS + os.sep):
        return None
    if p.startswith(_KEPT) or (p + os.sep) in _KEPT:
        return None
    return p[len(_ROOT) + 1 :]


def _audit(event, args):
    if event == "open":
        target = args[0] if args else None
        if isinstance(target, int):  # an open file descriptor, not a path
            return
    elif event in ("os.listdir", "os.scandir"):
        target = args[0] if args else "."
        if target is None:
            target = "."
    else:
        return
    if target is None:
        return
    rel = _outside_kept(target)
    if rel is None:
        return
    try:
        with open(_OUT, "a", encoding="utf-8") as f:  # _OUT is outside docs/, so no recursion
            f.write(rel + "\n")
    except OSError:
        _fail_closed()


def _fail_closed():
    """A read we could not record must not leave an empty file that says "nothing read".

    Lead's condition (01M93R1CZ9): on a failed write, make the run ineligible. Remove the out
    file (the hook then sees "absent") and also try a sidecar marker (the hook treats it as a
    read). Either one is enough for the hook to record only the plain pass.
    """
    try:
        os.remove(_OUT)
    except OSError:
        pass
    try:
        with open(_OUT + ".failed", "a", encoding="utf-8") as f:
            f.write("write-failed\n")
    except OSError:
        pass


if _OUT:
    try:
        open(_OUT, "a").close()  # the file existing says the audit loaded
    except OSError:
        pass
    sys.addaudithook(_audit)


def _run_next_sitecustomize():
    for d in sys.path:
        if os.path.abspath(d or ".") == _HERE:
            continue
        candidate = os.path.join(d or ".", "sitecustomize.py")
        if os.path.isfile(candidate):
            spec = importlib.util.spec_from_file_location("_piper_next_sitecustomize", candidate)
            if spec and spec.loader:
                spec.loader.exec_module(importlib.util.module_from_spec(spec))
            return


_run_next_sitecustomize()
