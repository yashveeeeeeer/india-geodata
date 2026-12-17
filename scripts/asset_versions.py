"""Generate stable cache keys before Jekyll renders Pages."""
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "docs"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()[:16]


def versions():
    result = {}
    for kind in ("js", "css"):
        result[kind] = {
            path.stem: digest(path)
            for path in sorted((ROOT / "assets" / kind).glob("*." + kind))
        }
    result["maps"] = {
        path.name.removesuffix(".topo.json"): digest(path)
        for path in sorted((ROOT / "maps/data").glob("*.topo.json"))
    }
    result["xlsx"] = digest(ROOT / "assets/vendor/xlsx.full.min.js")
    result["favicon"] = digest(ROOT / "assets/favicon.svg")
    return result


if __name__ == "__main__":
    output = ROOT / "_data/asset_versions.json"
    output.write_text(json.dumps(versions(), indent=2) + "\n", encoding="utf-8")
