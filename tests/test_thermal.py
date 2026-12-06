"""Offline algorithm fixtures and separately identified real Phase 0 regression checks."""

import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import Point, box
from tooling.thermal import process as thermal
from tooling.thermal.analysis import key
from tooling.thermal.common import OUT, ZONES, sha
from tooling.thermal.geography import UTM, geometries, project


class ThermalFixtures(unittest.TestCase):
    def layers(self, size=(1, 1)):
        return {
            k: np.full(size, value, dtype=dtype)
            for k, value, dtype in (
                ("lwir11", 42000, "uint16"),
                ("qa_pixel", 192, "uint16"),
                ("qa_radsat", 0, "uint16"),
                ("qa", 180, "int16"),
                ("emis", 9880, "int16"),
                ("cdist", 250, "int16"),
            )
        }

    def test_scaled_units_and_fill(self):
        t = thermal.celsius(np.array([0, 42000], dtype="uint16"))
        self.assertTrue(np.isnan(t[0]))
        self.assertAlmostEqual(float(t[1]), 19.40684, places=4)

    def test_each_qa_condition(self):
        a = self.layers()
        t = thermal.celsius(a["lwir11"])
        self.assertFalse(thermal.reasons(a, t, 100).any())
        for bit in range(6):
            b = dict(a, qa_pixel=a["qa_pixel"] | (1 << bit))
            self.assertTrue(thermal.reasons(b, t, 100).any(), bit)
        for shift in (8, 10, 12, 14):
            b = dict(a, qa_pixel=a["qa_pixel"] | (2 << shift))
            self.assertTrue(thermal.reasons(b, t, 100).any(), shift)
        for layer, value in [
            ("qa_pixel", 64),
            ("qa_radsat", 1),
            ("cdist", 99),
            ("qa", 301),
            ("qa", -9999),
            ("emis", -9999),
            ("emis", 9600),
            ("emis", 10001),
        ]:
            b = dict(a)
            b[layer] = np.full((1, 1), value)
            self.assertTrue(thermal.reasons(b, t, 100).any(), layer)
        self.assertTrue(thermal.reasons(a, np.array([[0.5]]), 100).any())

    def test_support_percentiles_fahrenheit_and_abstention(self):
        a = self.layers((20, 20))
        zone = np.ones((20, 20), bool)
        t = np.tile(np.arange(20), (20, 1))
        flags = np.zeros_like(t)
        s = thermal.stats(t, flags, zone, a)
        self.assertEqual((s["median_c"], s["median_f"], s["iqr_c"]), (9.5, 49.1, 9.5))
        self.assertEqual(s["footprint_equivalents"], 36)
        flags[:10] = 2
        s = thermal.stats(t, flags, zone, a)
        self.assertFalse(s["sufficient"])
        self.assertNotIn("median_c", s)
        self.assertEqual(s["cloud_fraction"], 0.5)
        self.assertFalse(thermal.stats(t, flags, ~zone, a)["sufficient"])

    def test_asset_and_duplicate_handling(self):
        with self.assertRaisesRegex(ValueError, "cdist"):
            thermal.require_assets({"assets": {"lwir11": {}, "qa_pixel": {}}})
        row = dict(
            catalog="landsat-c2-l2",
            satellite="landsat-8",
            path="022",
            row="033",
            level="L2SP",
            tier="T1",
            west=1,
            east=1,
            product="A",
            acquired="2018-06-07T16:30:00Z",
            scene="alias1",
        )
        revision = dict(row, product="B", scene="alias2")
        self.assertEqual(key(row), key(revision))
        self.assertEqual(
            thermal.candidates([revision, row, dict(row, tier="T2", product="Z")]),
            [revision],
        )
        self.assertEqual(
            thermal.parse_mtl('GROUP = A\n X = "ok"\nEND_GROUP = A\nEND'),
            {"A": {"X": "ok"}},
        )

    def test_projection_and_shorelines(self):
        g = geometries()
        point = Point(-87.756, 38.354)
        utm = project(point)
        self.assertTrue(425000 < utm.x < 440000 and 4240000 < utm.y < 4250000)
        self.assertLess(project(utm, UTM, "EPSG:4326").distance(point), 1e-8)
        self.assertTrue(all(p.is_valid for p in g.values()))
        for name, site in [
            ("west", "Gibson"),
            ("east", "Gibson"),
            ("control", "Dogwood"),
        ]:
            shore = project(g[site, 0]).boundary
            for d in thermal.BUFFERS:
                core = project(g[name, d])
                self.assertGreater(core.area, 1e5)
                self.assertGreater(shore.distance(core), d - 1)
            self.assertGreater(g[name, 90].area, g[name, 150].area)
            self.assertGreater(g[name, 150].area, g[name, 180].area)
        self.assertLess(g["west", 150].intersection(g["east", 150]).area, 1e-12)

    def test_cached_repeat_is_identical(self):
        # Deliberately synthetic algorithm fixture in a temporary directory.
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            transform = from_origin(430000, 4246000, 30, 30)
            shapes = {}
            for name, bounds in [
                ("west", (430000, 4245400, 430300, 4246000)),
                ("east", (430300, 4245400, 430600, 4246000)),
                ("control", (430000, 4245400, 430600, 4246000)),
            ]:
                for d in thermal.BUFFERS:
                    shapes[name, d] = project(box(*bounds), UTM, "EPSG:4326")
            for site in ("Gibson", "Dogwood"):
                np.savez_compressed(base / (site + ".npz"), **self.layers((20, 20)))
            meta = dict(
                grids={
                    n: dict(transform=list(transform)[:6])
                    for n in ("Gibson", "Dogwood")
                }
            )
            with (
                patch.object(thermal, "DATA", base / "out"),
                patch.object(thermal, "geometries", return_value=shapes),
                patch.object(thermal, "acquire", return_value=(base, meta)),
            ):
                first = thermal.process(dict(product="fixture"))
                second = thermal.process(dict(product="fixture"))
            self.assertEqual(first, second)
            self.assertEqual(first["status"], "accepted")
            self.assertEqual(first["west_minus_east_c"], 0)


class RealObservationIntegration(unittest.TestCase):
    def test_pinned_observations_and_provenance(self):
        records = list(
            csv.DictReader((OUT / "measurements.csv").read_text().splitlines())
        )
        self.assertEqual(len(records), 60)
        self.assertEqual(sum(r["status"] == "accepted" for r in records), 11)
        for r in records:
            directory = OUT / "observations" / r["product"]
            evidence = json.loads((directory / "observation.json").read_text())
            self.assertEqual(evidence["source"]["product"], r["product"])
            self.assertEqual(evidence["zones_sha256"], sha(ZONES))
            self.assertIsNone(evidence["published_at"])
            self.assertTrue(
                all("?" not in url for url in evidence["source"]["assets"].values())
            )
            for name, digest in evidence["artifacts"].items():
                self.assertEqual(sha(directory / name), digest)
        example = next(r for r in records if r["acquired"].startswith("2026-08-24"))
        self.assertAlmostEqual(float(example["delta_c"]), 3.548, places=3)
        directory = OUT / "observations" / example["product"]
        with (
            rasterio.open(directory / "Gibson-temperature.tif") as t,
            rasterio.open(directory / "Gibson-quality.tif") as q,
        ):
            self.assertEqual(t.transform, q.transform)
            self.assertEqual(t.crs.to_string(), UTM)
            np.testing.assert_array_equal(t.read(1, masked=True).mask, q.read(1) != 0)
