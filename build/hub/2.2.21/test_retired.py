import ast
import json
from pathlib import Path
from types import SimpleNamespace

root = Path(__file__).resolve().parents[3]
tree = ast.parse((root / "hub-installer/kbl_hub.py").read_text(encoding="utf-8"))
ns = {}
for node in tree.body:
    if isinstance(node, ast.Assign) and any(isinstance(x, ast.Name) and x.id in {"DEFAULT_APPS", "ENTRYPOINT_HINTS", "FILENAME_APP_HINTS", "RETIRED_APP_IDS"} for x in node.targets):
        exec(compile(ast.Module(body=[node], type_ignores=[]), "<hub-test>", "exec"), ns)
    elif isinstance(node, ast.For) and isinstance(node.target, ast.Name) and node.target.id == "_retired":
        exec(compile(ast.Module(body=[node], type_ignores=[]), "<hub-test>", "exec"), ns)
    elif isinstance(node, ast.For) and isinstance(node.target, ast.Tuple) and any(isinstance(x, ast.Name) and x.id == "_hint" for x in node.target.elts):
        exec(compile(ast.Module(body=[node], type_ignores=[]), "<hub-test>", "exec"), ns)
retired = ns["RETIRED_APP_IDS"]
expected = {a["app_id"] for a in json.loads((root / "manifest.json").read_text(encoding="utf-8"))["apps"]}
assert len(expected) == 7 and not expected & retired
assert not retired & ns["DEFAULT_APPS"].keys()
assert not retired & ns["ENTRYPOINT_HINTS"].keys()
assert not retired & set(ns["FILENAME_APP_HINTS"].values())
assert not retired & json.loads((root / "hub-installer/bundled_catalog.json").read_text(encoding="utf-8")).keys()
for node in ast.walk(tree):
    if isinstance(node, ast.FunctionDef) and node.name in {"all_ids", "archived_ids", "candidate", "_publish_package"}:
        exec(compile(ast.Module(body=[node], type_ignores=[]), "<hub-test>", "exec"), ns)
mixed = dict.fromkeys(expected | retired)
fake = SimpleNamespace(remote_apps=mixed, bundled=mixed, local_descriptors=mixed, registry={"apps": mixed, "archived_apps": list(retired | {"kbl-agenda"})}, _scan_local_descriptors=lambda: None)
assert set(ns["all_ids"](fake)) == expected
assert ns["archived_ids"](fake) == {"kbl-agenda"}
for app_id in retired:
    assert ns["candidate"](fake, app_id) is None
    try:
        ns["_publish_package"](fake, app_id, "1.0.0", "unused.zip")
    except RuntimeError as exc:
        assert "descontinuado" in str(exc)
    else:
        raise AssertionError(app_id)
print("RETIRED_APPS_FILTER_OK")
