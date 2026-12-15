#!/usr/bin/env python3
"""Check that a chat-module extraction moved code without changing it (issue 2580).

Concept: docs/internal/architecture/plan-2580-chat-module-extraction-2026-12-09.md

Arch's extraction plan (docs/internal/architecture/plan-2580-chat-module-extraction-2026-12-09.md)
moves ``IntentService`` methods into ``services/intent_service/handlers/<family>.py`` as
module-level functions, and leaves each method behind as a delegator. This compares the tree it is
run in with a base ref and reports, for one handlers module:

- every function in the module was a method of ``IntentService`` (or a module-level function of
  the chat module) at the base ref, under the same name or the name with its leading underscores
  (rule 1), and its syntax tree is the same once ``svc`` is read as ``self``, the function's name
  and its first parameter's annotation aside;
- each such method is now a delegator: an import of the moved function and one return of a call to
  it that passes every parameter through, with the signature it had before;
- nothing else in the chat module changed: every other top-level statement and every other member
  of the class has the same syntax tree as at the base ref.
- every name the handlers module reads is one it defines, imports or takes as a parameter, or a
  builtin. A method read the chat module's top-level imports for free; a moved function does not.
  The comparison above cannot see that: the body is unchanged and the name is simply not there.
  (2026-12-14: a moved handler read a name its new module did not import, and its own ``except``
  turned the error into a polite reply. Only a behaviour test caught it.)

It also lists, without failing, every test that patches on the chat module a name the handlers
module imports for itself (``patch("services.intent.intent_service.NAME")``). Moved code reads
that name from its own module, so such a patch no longer reaches it: read each one and point it at
the handlers module if the test runs moved code.

A syntax-tree comparison ignores layout and comments (the formatter re-wraps a line once it is four
columns shorter), and catches a changed string, name, default, decorator or statement.

Usage: scripts/check_chat_move.py BASE_REF HANDLERS_FILE
Exit 0: every check passed. Exit 1: a difference, named. Exit 2: could not read an input.
"""

from __future__ import annotations

import ast
import builtins
import inspect
import subprocess
import symtable
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHAT = "services/intent/intent_service.py"
FUNCS = (ast.FunctionDef, ast.AsyncFunctionDef)


def _base_source(ref: str, path: str) -> str:
    return subprocess.run(
        ["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout


def _service_class(tree: ast.Module) -> ast.ClassDef:
    return next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "IntentService")


class _SvcToSelf(ast.NodeTransformer):
    def visit_Name(self, node: ast.Name) -> ast.AST:
        if node.id == "svc":
            node.id = "self"
        return node

    def visit_arg(self, node: ast.arg) -> ast.AST:
        if node.arg == "svc":
            node.arg = "self"
            node.annotation = None
        return node


def _clean_docstring(fn: ast.AST) -> None:
    """A docstring's indentation moves with its function; compare it as ``inspect.cleandoc``."""
    body = getattr(fn, "body", [])
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
        if isinstance(body[0].value.value, str):
            body[0].value.value = inspect.cleandoc(body[0].value.value)


def _comparable(fn: ast.AST, *, moved: bool) -> str:
    fn = ast.parse(ast.unparse(fn)).body[0]  # a private copy
    if moved:
        fn = _SvcToSelf().visit(fn)
    fn.name = "_"
    fn.decorator_list = []
    _clean_docstring(fn)
    return ast.dump(fn)


def _is_static(fn: ast.AST) -> bool:
    return any(isinstance(d, ast.Name) and d.id == "staticmethod" for d in fn.decorator_list)


def _pass_through(fn: ast.AST) -> str:
    a = fn.args
    names = [x.arg for x in a.posonlyargs + a.args]
    parts = list(names)
    if a.vararg:
        parts.append("*" + a.vararg.arg)
    parts += [f"{k.arg}={k.arg}" for k in a.kwonlyargs]
    if a.kwarg:
        parts.append("**" + a.kwarg.arg)
    return ", ".join(parts)


def _delegator_problem(now: ast.AST, target: str, module: str) -> str | None:
    body = list(now.body)
    if len(body) != 2:
        return f"body has {len(body)} statements, expected an import and a return"
    imp, ret = body
    if not (
        isinstance(imp, ast.ImportFrom)
        and imp.module == module
        and [a.name for a in imp.names] == [target]
    ):
        return "first statement is not the import of the moved function"
    want = f"{target}({_pass_through(now)})"
    if isinstance(now, ast.AsyncFunctionDef):
        want = "await " + want
    if not isinstance(ret, ast.Return) or ret.value is None or ast.unparse(ret.value) != want:
        return f"return is not `{want}`"
    return None


def _signature(fn: ast.AST) -> str:
    return ast.dump(fn.args) + "|" + (ast.dump(fn.returns) if fn.returns else "")


_MODULE_NAMES = frozenset(dir(builtins)) | {
    "__name__",
    "__file__",
    "__doc__",
    "__package__",
    "__spec__",
    "__builtins__",
}


def undefined_names(source: str, filename: str = "<handlers>") -> list[str]:
    """Names the module reads and nothing binds: ``where: `name` (line N)``, sorted.

    The compiler's own symbol tables decide what each scope binds, so parameters, locals, imports
    inside a function, comprehension targets and nested scopes are read as Python reads them. A
    name a function leaves to the module must be bound at the module's top level (an import under
    ``if TYPE_CHECKING:`` counts) or be a builtin. A name in a string annotation is not read.
    """
    top = symtable.symtable(source, filename, "exec")
    module_bound = {
        sym.get_name()
        for sym in top.get_symbols()
        if sym.is_assigned() or sym.is_imported() or sym.is_namespace()
    }
    known = module_bound | _MODULE_NAMES

    # Where each name is first read, per top-level function or class (the place to go and look).
    first_line: dict[tuple[str, str], int] = {}
    for top_node in ast.parse(source).body:
        where = getattr(top_node, "name", None)
        if not isinstance(top_node, (*FUNCS, ast.ClassDef)):
            where = "module level"
        for node in ast.walk(top_node):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                key = (where, node.id)
                if key not in first_line or node.lineno < first_line[key]:
                    first_line[key] = node.lineno

    found: set[str] = set()

    def walk(table: symtable.SymbolTable, where: str) -> None:
        for sym in table.get_symbols():
            name = sym.get_name()
            if not sym.is_referenced() or name in known:
                continue
            if table.get_type() == "module":
                unbound = not (sym.is_assigned() or sym.is_imported() or sym.is_namespace())
            else:
                # Left to the module (not a local, a parameter, or a name of an enclosing function).
                unbound = sym.is_global()
            if unbound:
                found.add(f"{where}: `{name}` (line {first_line.get((where, name), 0)})")
        for child in table.get_children():
            walk(child, child.get_name() if table.get_type() == "module" else where)

    walk(top, "module level")
    return sorted(found)


def check(base_ref: str, handlers_path: str) -> list[str]:
    problems: list[str] = []
    base_tree = ast.parse(_base_source(base_ref, CHAT))
    now_tree = ast.parse((ROOT / CHAT).read_text())
    handlers_tree = ast.parse((ROOT / handlers_path).read_text())
    module = handlers_path[:-3].replace("/", ".")

    base_methods = {n.name: n for n in _service_class(base_tree).body if isinstance(n, FUNCS)}
    now_methods = {n.name: n for n in _service_class(now_tree).body if isinstance(n, FUNCS)}
    base_tops = {n.name: n for n in base_tree.body if isinstance(n, FUNCS)}
    now_tops = {n.name: n for n in now_tree.body if isinstance(n, FUNCS)}

    moved_methods: set[str] = set()
    moved_tops: set[str] = set()
    lines = 0
    for fn in (n for n in handlers_tree.body if isinstance(n, FUNCS)):
        origin = next((m for m in base_methods if m == fn.name or m.lstrip("_") == fn.name), None)
        if origin is not None:
            old = base_methods[origin]
            static = _is_static(old)
            new_cmp = _comparable(fn, moved=not static)
            if not static and (not fn.args.args or fn.args.args[0].arg != "svc"):
                problems.append(f"{fn.name}: first parameter is not `svc`")
            if any(isinstance(s, ast.Name) and s.id == "self" for s in ast.walk(fn)):
                problems.append(f"{fn.name}: still reads `self`")
            if _comparable(old, moved=False) != new_cmp:
                problems.append(
                    f"{fn.name}: body differs from IntentService.{origin} at {base_ref}"
                )
            moved_methods.add(origin)
            now = now_methods.get(origin)
            if now is None:
                problems.append(f"{origin}: no delegator left on IntentService")
            else:
                if _signature(now) != _signature(old) or [
                    ast.dump(d) for d in now.decorator_list
                ] != [ast.dump(d) for d in old.decorator_list]:
                    problems.append(f"{origin}: delegator's signature or decorators changed")
                why = _delegator_problem(now, fn.name, module)
                if why:
                    problems.append(f"{origin}: not a delegator ({why})")
        elif fn.name in base_tops:
            if _comparable(base_tops[fn.name], moved=False) != _comparable(fn, moved=False):
                problems.append(f"{fn.name}: differs from the module-level function at {base_ref}")
            if fn.name in now_tops:
                problems.append(f"{fn.name}: still defined in the chat module too")
            moved_tops.add(fn.name)
        else:
            problems.append(f"{fn.name}: not in the chat module at {base_ref} (new code in a move)")
            continue
        lines += fn.end_lineno - fn.lineno + 1

    # Nothing else in the chat module changed.
    def others(tree: ast.Module) -> list[str]:
        out = []
        for n in tree.body:
            if isinstance(n, FUNCS) and n.name in moved_tops:
                continue
            if isinstance(n, ast.ClassDef) and n.name == "IntentService":
                for m in n.body:
                    if isinstance(m, FUNCS) and m.name in moved_methods:
                        continue
                    out.append(ast.dump(m))
                continue
            out.append(ast.dump(n))
        return out

    base_others, now_others = others(base_tree), others(now_tree)
    if base_others != now_others:
        problems.append(
            f"the chat module changed outside the moved functions "
            f"({len(base_others)} other statements at {base_ref}, {len(now_others)} now)"
        )

    for missing in undefined_names((ROOT / handlers_path).read_text(), handlers_path):
        problems.append(f"reads a name the module does not define or import, {missing}")

    print(
        f"check_chat_move: {handlers_path} against {base_ref}: "
        f"{len(moved_methods)} methods and {len(moved_tops)} module-level functions moved, "
        f"{lines} lines; {len(now_others)} other statements compared; "
        f"{len(problems)} problem(s)"
    )
    return problems


def patches_that_no_longer_reach(handlers_path: str) -> list[str]:
    """Tests that patch, on the chat module, a name the handlers module binds by import."""
    import re

    bound: set[str] = set()
    for n in ast.parse((ROOT / handlers_path).read_text()).body:
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            bound |= {(a.asname or a.name).split(".")[0] for a in n.names}
    bound -= {"annotations", "TYPE_CHECKING"}
    dotted = re.compile(r"services\.intent\.intent_service\.([A-Za-z_]\w*)")
    by_object = re.compile(r"(?:patch\.object|setattr)\(\s*[\w.]+\s*,\s*[\"']([A-Za-z_]\w*)[\"']")
    out = []
    for path in sorted((ROOT / "tests").rglob("*.py")):
        text = path.read_text(encoding="utf-8", errors="replace")
        if "intent_service" not in text:
            continue
        for rx in (dotted, by_object):
            for m in rx.finditer(text):
                if m.group(1) in bound:
                    line = text.count("\n", 0, m.start()) + 1
                    out.append(f"{path.relative_to(ROOT)}:{line}: {m.group(1)}")
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    try:
        problems = check(argv[1], argv[2])
    except (subprocess.CalledProcessError, OSError, StopIteration, SyntaxError) as exc:
        print(f"check_chat_move: could not read an input ({type(exc).__name__}: {exc})")
        return 2
    for p in problems:
        print("  DIFFERS:", p)
    notes = patches_that_no_longer_reach(argv[2])
    print(f"  patches on the chat module of a name the handlers module imports: {len(notes)}")
    for note in notes:
        print("  READ:", note)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
