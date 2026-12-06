"""Explain recorded rejections using saved baseline mask bits. No source raster access."""

import csv
import json

import numpy as np
import rasterio
from rasterio.features import geometry_mask

from .common import OUT, rows
from .geography import geometries, project

# The uncertainty screen is kept separate because ST_QA incorporates cloud distance.
FLAGS = {
    "direct_cloud": 2,
    "cloud_proximity": 64,
    "st_uncertainty": 32,
    "freeze": 4,
    "nonwater": 8,
    "fill": 1,
    "saturation": 16,
    "emissivity_or_high_temperature": 128,
}


def diagnose():
    zones = geometries()
    cores = {name: project(zones[name, 150]) for name in ("west", "east")}
    report = []
    with (OUT / "measurements.csv").open() as file:
        rejected = [r for r in csv.DictReader(file) if r["status"] != "accepted"]
    for row in rejected:
        directory = OUT / "observations" / row["product"]
        receipt = json.loads((directory / "observation.json").read_text())
        recipe = receipt["recipe"]
        with rasterio.open(directory / "Gibson-quality.tif") as ds:
            mask = ds.read(1)
            for name, geom in cores.items():
                inside = geometry_mask([geom], mask.shape, ds.transform, invert=True)
                flags = mask[inside]
                stats = receipt["statistics"][name]
                assert len(flags) == stats["total_cells"]
                assert not np.any(flags & 256)
                assert np.count_nonzero(flags == 0) == stats["valid_cells"]
                counts = {
                    label: int(np.count_nonzero(flags & bit))
                    for label, bit in FLAGS.items()
                }
                cloud_or_near = int(np.count_nonzero(flags & (2 | 64)))
                available = len(flags) - cloud_or_near
                fails_cloud_alone = (
                    available / len(flags) < recipe["min_fraction"]
                    or available * abs(ds.transform.a * ds.transform.e)
                    < recipe["min_area_m2"]
                )
                report.append(
                    dict(
                        product=row["product"],
                        acquired=row["acquired"],
                        decision=row["status"],
                        core=name,
                        sufficient=stats["sufficient"],
                        total_cells=len(flags),
                        valid_cells=stats["valid_cells"],
                        valid_fraction=stats["valid_fraction"],
                        cloud_or_near_cells=cloud_or_near,
                        cloud_or_near_alone_fails=fails_cloud_alone,
                        **counts,
                    )
                )
    return report


if __name__ == "__main__":
    rows(OUT / "rejection-diagnostics.csv", diagnose())
