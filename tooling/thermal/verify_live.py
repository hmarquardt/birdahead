"""Explicit single-product cold replay in temporary storage. No cloud writes."""

import csv
import json
import tempfile
import time
from pathlib import Path
from unittest.mock import patch
from .common import OUT, PRIVATE
from . import process as thermal

PRODUCT = "LC09_L2SP_022033_20260824_20260825_02_T1"


def verify():
    entries = list(csv.DictReader((OUT / "landsat.csv").read_text().splitlines()))
    entry = next(
        r
        for r in entries
        if r["product"] == PRODUCT and r["catalog"] == "landsat-c2-l2"
    )
    baseline = json.loads((thermal.DATA / PRODUCT / "observation.json").read_text())
    with tempfile.TemporaryDirectory(dir=PRIVATE) as tmp:
        start = time.monotonic()
        with (
            patch.object(thermal, "PRIVATE", Path(tmp)),
            patch.object(thermal, "DATA", Path(tmp) / "results"),
        ):
            replay = thermal.process(entry)
            for k in ("artifacts", "statistics", "sensitivity", "west_minus_east_c"):
                if replay[k] != baseline[k]:
                    raise ValueError("replay disagreement: " + k)
            if replay["source"]["windows"] != baseline["source"]["windows"]:
                raise ValueError("source window digest mismatch")
            print(
                f"Identical source windows, four rasters and summaries. {time.monotonic() - start:.2f} s."
            )


if __name__ == "__main__":
    PRIVATE.mkdir(parents=True, exist_ok=True)
    verify()
