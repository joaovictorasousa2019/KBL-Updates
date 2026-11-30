"""Retira aplicativos descontinuados sem apagar dados locais."""
from pathlib import Path
import ast

p = Path(__file__).resolve().parents[3] / "hub-installer" / "kbl_hub.py"
t = p.read_text(encoding="utf-8")
def replace_once(old, new):
    global t
    if t.count(old) != 1:
        raise RuntimeError("Âncora inválida: " + old[:100])
    t = t.replace(old, new, 1)

replace_once('HUB_VERSION = "2.2.20"', 'HUB_VERSION = "2.2.21"')
replace_once('EXCLUDED_ENTRYPOINTS = {', '''RETIRED_APP_IDS = frozenset({
    "auditor-nfse", "imobilizado-new-line", "intercompany-grupo",
    "irpj-csll", "ecac", "kbl-coletor", "coletor",
    "balancete-inteligente", "dominio-api",
})
for _retired in RETIRED_APP_IDS:
    DEFAULT_APPS.pop(_retired, None)
    ENTRYPOINT_HINTS.pop(_retired, None)
for _hint, _app_id in list(FILENAME_APP_HINTS.items()):
    if _app_id in RETIRED_APP_IDS:
        del FILENAME_APP_HINTS[_hint]

EXCLUDED_ENTRYPOINTS = {''')
start = t.index("    def all_ids(self):")
end = t.index("\n    def ", start + 1)
block = t[start:end]
if block.count("return ids") != 1:
    raise RuntimeError("all_ids incompatível")
t = t[:start] + block.replace("return ids", "return [i for i in ids if i not in RETIRED_APP_IDS]") + t[end:]
replace_once('return {str(x) for x in raw if str(x).strip()}', 'return {str(x) for x in raw if str(x).strip() and str(x) not in RETIRED_APP_IDS}')
replace_once('    def candidate(self, app_id):\n', '    def candidate(self, app_id):\n        if app_id in RETIRED_APP_IDS:\n            return None\n')
replace_once('    def _publish_package(self, app_id, version, file_path):\n', '    def _publish_package(self, app_id, version, file_path):\n        if app_id in RETIRED_APP_IDS:\n            raise RuntimeError("Aplicativo descontinuado: " + app_id)\n')
ast.parse(t)
p.write_text(t, encoding="utf-8")
print("KBL Hub 2.2.21: aplicativos descontinuados removidos da interface e publicação")
