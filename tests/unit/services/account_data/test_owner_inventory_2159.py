"""Issue 2159 step 1: the owner inventory lives in services, and erase reads that one copy.

Arch's order (decisions.log, 2026-12-04): the inventory move, then the disposition census, then
the measurement, then the delivery. This file holds the move: one list, read by the erase script
today and by the export build next, in a module that needs no application import and no database.
The census itself is unchanged and stays in
``tests/test_architecture_enforcement.py::TestEraseUserCensus2064``.
"""

import ast
import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MODULE = ROOT / "services/account_data/owner_inventory.py"

inventory = importlib.import_module("services.account_data.owner_inventory")
erase_user = importlib.import_module("scripts.erase_user")

MOVED = (
    "ALLOW_LIST",
    "OWNER_COLUMN_NAMES",
    "PLAN",
    "SCOPE_QUERIES",
    "Step",
    "fk_census",
    "is_owner_column",
    "plan_tables",
    "unplanned",
    "user_owned_tables",
)


def test_the_erase_script_reads_the_one_copy():
    for name in MOVED:
        assert getattr(erase_user, name) is getattr(inventory, name), name


def test_the_erase_script_defines_none_of_the_moved_names_itself():
    tree = ast.parse((ROOT / "scripts/erase_user.py").read_text())
    defined = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            defined.add(node.name)
        elif isinstance(node, ast.Assign):
            defined.update(t.id for t in node.targets if isinstance(t, ast.Name))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            defined.add(node.target.id)
    assert defined & set(MOVED) == set()


def test_the_inventory_module_imports_only_the_standard_library():
    """The erase script loads it in the deployed image before any database work."""
    tree = ast.parse(MODULE.read_text())
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, "no relative import"
            roots.add((node.module or "").split(".")[0])
    assert roots <= {"__future__", "dataclasses", "typing"}, roots
    assert roots <= set(sys.stdlib_module_names) | {"__future__"}


def test_the_plan_ends_with_the_account_and_names_each_table_once():
    tables = inventory.plan_tables()
    assert tables[-1] == "users"
    assert len(tables) == len(set(tables))
    assert len(tables) >= 40, "a pass means nothing if the plan emptied"


def test_the_packages_above_the_module_import_nothing():
    """Arch, 2026-12-18: the script loads the module in the image before any database
    work, and importing it also runs ``services/__init__.py`` and
    ``services/account_data/__init__.py``. An import added to either would load the app
    there, and the module's own import pin would not notice."""
    for path in ("services/__init__.py", "services/account_data/__init__.py"):
        tree = ast.parse((ROOT / path).read_text())
        imports = [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
        assert imports == [], path
