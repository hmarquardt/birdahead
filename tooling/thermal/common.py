"""Local-only paths and bounded public metadata retrieval."""

import csv
import hashlib
import json
from pathlib import Path
import tempfile
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "experiments/thermal"
PRIVATE = ROOT / "experiments/private/thermal"
PC = "https://planetarycomputer.microsoft.com/api/stac/v1"
US = "https://landsatlook.usgs.gov/stac-server"
NHD = "https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer"
ZONES = OUT / "sampling-v1.geojson"
BBOX = "-87.782,38.334,-87.733,38.374"
END = "2026-12-05T20:30:00Z"


def fetch(url, params=None):
    if params:
        url += "?" + urlencode(params)
    with urlopen(url, timeout=90) as response:
        data = response.read(32_000_001)
        if len(data) > 32_000_000:
            raise ValueError("metadata response budget exceeded")
        return json.loads(data)


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as tmp:
        json.dump(obj, tmp, sort_keys=True, separators=(",", ":"), allow_nan=False)
        tmp.write("\n")
    Path(tmp.name).replace(path)


def rows(path, records):
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
