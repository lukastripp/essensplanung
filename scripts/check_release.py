"""Check consistency of package and public release metadata."""
from pathlib import Path
import json
import re

root = Path(__file__).resolve().parents[1]
component = root / "custom_components" / "essensplanung"
manifest = json.loads((component / "manifest.json").read_text())
hacs = json.loads((root / "hacs.json").read_text())
version = manifest["version"]
assert re.fullmatch(r"\d+\.\d+\.\d+", version), version
assert manifest["domain"] == "essensplanung"
assert manifest["config_flow"] is True
assert manifest["codeowners"] and manifest["documentation"] and manifest["issue_tracker"]
assert (component / "const.py").read_text().find(f'VERSION = "{version}"') >= 0
assert f"Version {version}" in (component / "frontend" / "essensplanung-panel.js").read_text()
assert all((component / p).is_file() for p in (
    "__init__.py", "config_flow.py", "store.py", "import_transfer.py", "sensor.py", "binary_sensor.py",
    "calendar.py", "todo.py", "brand/icon.png", "translations/de.json", "translations/en.json"
))
assert hacs["name"] == manifest["name"]
assert (root / "LICENSE").is_file()
assert not any(component.rglob("*.sqlite3"))
assert not any(component.rglob("*.db"))
print(f"Release-Metadaten und Paketstruktur {version}: OK")
