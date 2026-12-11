"""The chat path's source text, for tests that pin what the code says (issue 2580, step 0).

The chat path was one module, ``services/intent/intent_service.py``, and many tests read that file
to pin a fact ("the only read of X is the refusing comparison"). Arch's extraction plan
(docs/internal/architecture/plan-2580-chat-module-extraction-2026-12-09.md) moves handler families
into ``services/intent_service/handlers/``. A pin that reads one file by name would then break on a
move while still being true. These helpers make source pins follow the code:

- ``chat_path_files()``: every chat-path file, repo-relative path to text. Today that is the one
  module; after each extraction step it also holds the handlers modules, with no test edited.
- ``chat_path_source()``: all of them as one text, each under a header line naming its path. Use it
  for "this text appears / never appears on the chat path".
- ``chat_path_file_source(path)``: one file's text, for a pin that must hold for one file only
  (say which file, as the plan asks). Also use it (or ``chat_path_files``) before ``ast.parse``:
  the joined text is NOT one parseable module (each file has its own ``from __future__`` line).
- ``chat_path_function_source(name)``: the source of every function or method with that name on
  the chat path, joined under header lines. After a move, ``IntentService._handle_x`` may be a
  thin delegator with the real body in a handlers module; ``inspect.getsource`` on the method
  would then read the delegator and a body pin would pass or fail for the wrong reason. This
  returns the delegator AND the body, so "X is in the handler" stays true and "X is never in the
  handler" stays strict. Raises if no such function exists (a renamed handler must fail loudly).

A pin that breaks after these helpers are in use is telling the truth.
"""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHAT_MODULE = "services/intent/intent_service.py"
HANDLERS_DIR = "services/intent_service/handlers"
_HEADER = "# ==== {path} ====\n"


def chat_path_paths() -> list[str]:
    """Repo-relative paths of the chat path's files: the module, then the handlers, sorted."""
    paths = [CHAT_MODULE]
    handlers = ROOT / HANDLERS_DIR
    if handlers.is_dir():
        paths += sorted(
            str(p.relative_to(ROOT)) for p in handlers.rglob("*.py") if "__pycache__" not in p.parts
        )
    return paths


# Read and parse once per run (the module is some 22,000 lines and dozens of pins ask for it).
# Keyed by ROOT so a test that points ROOT at a throwaway tree gets that tree, not this one.
_FILES: dict[str, dict[str, str]] = {}
_TREES: dict[str, dict[str, ast.Module]] = {}


def chat_path_files() -> dict[str, str]:
    key = str(ROOT)
    if key not in _FILES:
        _FILES[key] = {
            path: (ROOT / path).read_text(encoding="utf-8") for path in chat_path_paths()
        }
    return dict(_FILES[key])


def _trees() -> dict[str, ast.Module]:
    key = str(ROOT)
    if key not in _TREES:
        _TREES[key] = {path: ast.parse(text) for path, text in chat_path_files().items()}
    return _TREES[key]


def chat_path_file_source(path: str = CHAT_MODULE) -> str:
    files = chat_path_files()
    if path not in files:
        raise KeyError(f"{path} is not a chat-path file; the chat path is {sorted(files)}")
    return files[path]


def chat_path_source() -> str:
    return "".join(
        _HEADER.format(path=path) + text + "\n" for path, text in chat_path_files().items()
    )


def chat_path_function_source(name: str) -> str:
    """Every ``def``/``async def`` called ``name`` on the chat path, each under a header line."""
    found = []
    files = chat_path_files()
    for path, tree in _trees().items():
        text = files[path]
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
                segment = ast.get_source_segment(text, node)
                if segment:
                    found.append(
                        _HEADER.format(path=f"{path}:{node.lineno} {name}") + segment + "\n"
                    )
    if not found:
        raise LookupError(f"no function named {name!r} on the chat path ({chat_path_paths()})")
    return "".join(found)
