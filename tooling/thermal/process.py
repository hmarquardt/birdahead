"""Process fixed COG windows only. Example: uv run python -m tooling.thermal.process --sample"""

import argparse
import csv
from datetime import datetime, timezone
from functools import lru_cache
import time
import json
import math
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.transform import Affine
from rasterio.windows import Window, from_bounds
from .analysis import key
from .common import OUT, PRIVATE, ZONES, fetch, save, sha
from .geography import geometries, project, UTM

BANDS = ("lwir11", "qa_pixel", "qa_radsat", "qa", "cdist", "emis")
SCALE = 0.00341802
OFFSET = 149.0
BUFFERS = (90, 150, 180)
DISTANCES = (50, 100, 200)  # encoded in units of 0.01 km
RECIPE = dict(
    buffer_m=150,
    cloud_km=1,
    st_qa_max_K=3,
    emis_min=0.97,
    emis_max=1,
    liquid_min_c=1,
    liquid_max_c=45,
    min_fraction=0.60,
    min_area_m2=100000,
    qa_forbidden_bits=list(range(6)),
    qa_water_bit=7,
    thermal_resolution_m=100,
)
NODATA = -9999
DATA = OUT / "observations"


@lru_cache(maxsize=1)
def container_token():
    url = "https://planetarycomputer.microsoft.com/api/sas/v1/token/landsateuwest/landsat-c2"
    try:
        return fetch(url)["token"]
    except HTTPError as exc:
        wait = int(exc.headers.get("Retry-After", "60"))
        if exc.code != 429 or wait > 90:
            raise
        time.sleep(max(wait, 1))
        return fetch(url)["token"]


def require_assets(item):
    missing = set(BANDS).difference(item["assets"])
    if not {"mtl.json", "mtl.txt"}.intersection(item["assets"]):
        missing.add("MTL metadata")
    if missing:
        raise ValueError("Missing assets: " + ", ".join(sorted(missing)))


def celsius(dn):
    result = np.full(dn.shape, np.nan, dtype="float32")
    valid = dn != 0
    result[valid] = dn[valid].astype("float64") * SCALE + OFFSET - 273.15
    return result


def reasons(a, t, distance):
    """Bit field, multiple reasons can coexist. Bit 8 is reserved for outside core."""
    q = a["qa_pixel"]
    cloud = ((q & 30) != 0) | (((q >> 8) & 3) >= 2)
    # Medium/reserved or high confidence cloud shadow, snow/ice and cirrus.
    shadow_cirrus = (((q >> 10) & 3) >= 2) | (((q >> 14) & 3) >= 2)
    frozen = ((q & 32) != 0) | (((q >> 12) & 3) >= 2) | (t <= RECIPE["liquid_min_c"])
    flags = [
        ~np.isfinite(t) | ((q & 1) != 0),
        cloud | shadow_cirrus,
        frozen,
        (q & 128) == 0,
        a["qa_radsat"] != 0,
        (a["qa"] < 0) | (a["qa"] > RECIPE["st_qa_max_K"] * 100),
        a["cdist"] < distance,
        (a["emis"] < RECIPE["emis_min"] * 10000)
        | (a["emis"] > 10000)
        | (t > RECIPE["liquid_max_c"]),
    ]
    result = np.zeros(q.shape, dtype="uint16")
    for bit, flag in enumerate(flags):
        result |= flag.astype("uint16") << bit
    return result


def stats(t, flags, zone, a):
    valid = zone & (flags == 0)
    count = int(valid.sum())
    total = int(zone.sum())
    fraction = count / total if total else 0
    area = count * 900
    sufficient = fraction >= RECIPE["min_fraction"] and area >= RECIPE["min_area_m2"]
    summary = dict(
        valid_cells=count,
        total_cells=total,
        valid_fraction=round(fraction, 4),
        rejected_fraction=round(1 - fraction, 4),
        valid_area_m2=area,
        cloud_fraction=round(float(np.mean((flags[zone] & 2) != 0)), 4)
        if total
        else None,
        footprint_equivalents=round(area / 10000, 1),
        sufficient=sufficient,
    )
    if sufficient:
        values = np.percentile(t[valid], [0, 5, 25, 50, 75, 95, 100])
        summary.update(
            {
                key: round(float(v), 3)
                for key, v in zip(
                    ("min_c", "p05_c", "p25_c", "median_c", "p75_c", "p95_c", "max_c"),
                    values,
                )
            }
        )
        summary.update(
            iqr_c=round(float(values[4] - values[2]), 3),
            median_f=round(float(values[3]) * 1.8 + 32, 2),
            median_st_qa_K=round(float(np.median(a["qa"][valid])) * 0.01, 3),
            p95_st_qa_K=round(float(np.percentile(a["qa"][valid], 95)) * 0.01, 3),
            median_emis=round(float(np.median(a["emis"][valid])) * 0.0001, 5),
        )
    return summary


def window_for(g, ds):
    if ds.crs.to_string() != UTM or ds.res != (30, 30):
        raise ValueError("unexpected native grid")
    w = from_bounds(*project(g).buffer(100).bounds, transform=ds.transform)
    xmin, ymin = math.floor(w.col_off), math.floor(w.row_off)
    return Window(
        xmin,
        ymin,
        math.ceil(w.col_off + w.width) - xmin,
        math.ceil(w.row_off + w.height) - ymin,
    )


def parse_mtl(text):
    groups = {}
    group = None
    for line in text.splitlines():
        if "=" not in line:
            continue
        key, value = [part.strip().strip('"') for part in line.split("=", 1)]
        if key == "GROUP":
            group = groups.setdefault(value, {})
        elif key == "END_GROUP":
            group = None
        elif group is not None:
            group[key] = value
    return groups


def acquire(entry, zones):
    cache = PRIVATE / "windows" / entry["product"]
    receipt = cache / "source.json"
    if receipt.exists():
        m = json.loads(receipt.read_text())
        if "Dogwood" in m["grids"] and all(
            (cache / name).exists() and sha(cache / name) == digest
            for name, digest in m["windows"].items()
        ):
            return cache, m
    cache.mkdir(parents=True, exist_ok=True)
    item = fetch(entry["source"])
    require_assets(item)
    assets = item["assets"]
    for key, scale, offset in [
        ("lwir11", SCALE, OFFSET),
        ("qa", 0.01, 0),
        ("cdist", 0.01, 0),
        ("emis", 0.0001, 0),
    ]:
        band = assets[key]["raster:bands"][0]
        if band["scale"] != scale or band.get("offset", 0) != offset:
            raise ValueError("STAC calibration changed")
    token = container_token()

    def href(key):
        url = assets[key]["href"]
        if (
            not url.startswith(
                "https://landsateuwest.blob.core.windows.net/landsat-c2/"
            )
            or "?" in url
        ):
            raise ValueError("unexpected asset origin")
        return url + "?" + token

    try:
        metadata_band = "mtl.json"
        try:
            if metadata_band not in assets:
                raise KeyError(metadata_band)
            mtl = fetch(href(metadata_band))["LANDSAT_METADATA_FILE"]
        except (HTTPError, KeyError) as exc:
            if isinstance(exc, HTTPError) and exc.code != 404:
                raise
            metadata_band = "mtl.txt"
            with urlopen(href(metadata_band), timeout=30) as response:
                mtl = parse_mtl(response.read(200000).decode())
        record = mtl["LEVEL2_PROCESSING_RECORD"]
        calibration = mtl["LEVEL2_SURFACE_TEMPERATURE_PARAMETERS"]
        if (
            record["LANDSAT_PRODUCT_ID"] != entry["product"]
            or record["PROCESSING_LEVEL"] != "L2SP"
            or float(calibration["TEMPERATURE_MULT_BAND_ST_B10"]) != SCALE
            or float(calibration["TEMPERATURE_ADD_BAND_ST_B10"]) != OFFSET
        ):
            raise ValueError("MTL identity or calibration mismatch")
        grids = {}
        arrays = {site: {} for site in ("Gibson", "Dogwood")}
        if (
            receipt.exists()
            and (cache / "Gibson.npz").exists()
            and sha(cache / "Gibson.npz") == m["windows"]["Gibson.npz"]
        ):
            del arrays["Gibson"]
            grids["Gibson"] = m["grids"]["Gibson"]
        with rasterio.Env(
            GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
            CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".TIF",
            GDAL_HTTP_TIMEOUT="45",
            GDAL_HTTP_MAX_RETRY="1",
        ):
            for band in BANDS:
                with rasterio.open(href(band)) as ds:
                    if band == "lwir11" and ds.nodata != 0:
                        raise ValueError("unexpected thermal fill value")
                    for site, layers in arrays.items():
                        w = window_for(zones[(site, 0)], ds)
                        if w.width * w.height > 50000:
                            raise ValueError("window budget exceeded")
                        grid = dict(
                            transform=list(ds.window_transform(w))[:6],
                            window=list(w.flatten()),
                            crs=ds.crs.to_string(),
                        )
                        if grids.setdefault(site, grid) != grid:
                            raise ValueError("misregistered QA")
                        layers[band] = ds.read(
                            1,
                            window=w,
                            boundless=True,
                            fill_value=ds.nodata if ds.nodata is not None else 0,
                        )
        for site, layers in arrays.items():
            np.savez_compressed(cache / (site + ".npz"), **layers)
    except Exception as exc:
        # Network error strings can contain the private, short-lived SAS.
        raise RuntimeError(
            f"COG or metadata read failed for {entry['item']} ({type(exc).__name__})"
        ) from None
    m = dict(
        product=entry["product"],
        item_url=entry["source"],
        acquired=entry["acquired"],
        catalog_created=entry["created"],
        retrieved=datetime.now(timezone.utc).isoformat(),
        generated=record["DATE_PRODUCT_GENERATED"],
        software=record["PROCESSING_SOFTWARE_VERSION"],
        algorithm=record["ALGORITHM_SOURCE_SURFACE_TEMPERATURE"],
        calibration=calibration,
        grids=grids,
        assets={b: assets[b]["href"] for b in (*BANDS, metadata_band)},
        windows={f.name: sha(f) for f in (cache / "Gibson.npz", cache / "Dogwood.npz")},
    )
    save(receipt, m)
    return cache, m


def tif(path, array, transform, nodata, description):
    from tempfile import NamedTemporaryFile

    with NamedTemporaryFile(dir=path.parent, suffix=".tif", delete=False) as tmp:
        temporary = Path(tmp.name)
    try:
        write_raster(temporary, array, transform, nodata, description)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def write_raster(path, array, transform, nodata, description):
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=array.shape[0],
        width=array.shape[1],
        count=1,
        dtype=array.dtype,
        crs=UTM,
        transform=transform,
        compress="deflate",
        nodata=nodata,
    ) as ds:
        ds.write(array, 1)
        ds.set_band_description(1, description)


def process(entry):
    zones = geometries()
    cache, m = acquire(entry, zones)
    target = DATA / entry["product"]
    target.mkdir(parents=True, exist_ok=True)
    result = dict(
        source=m,
        recipe=RECIPE,
        zones_sha256=sha(ZONES),
        processor_sha256=sha(Path(__file__)),
        lock_sha256=sha(Path(__file__).resolve().parents[2] / "uv.lock"),
        gdal=rasterio.__gdal_version__,
        statistics={},
        sensitivity={},
        artifacts={},
    )
    for site, names in [("Gibson", ("west", "east")), ("Dogwood", ("control",))]:
        transform = Affine(*m["grids"][site]["transform"])
        with np.load(cache / (site + ".npz")) as arrays:
            a = dict(arrays)
        t = celsius(a["lwir11"])
        cores = {
            (name, b): geometry_mask(
                [project(zones[(name, b)])], t.shape, transform, invert=True
            )
            for name in names
            for b in BUFFERS
        }
        for d in DISTANCES:
            flags = reasons(a, t, d)
            for (name, b), zone in cores.items():
                s = stats(t, flags, zone, a)
                result["sensitivity"][f"{name}/{b}/{d}"] = {
                    k: s.get(k) for k in ("valid_fraction", "sufficient", "median_c")
                }
                if b == 150 and d == 100:
                    result["statistics"][name] = s
            if d == 100:
                inside = np.logical_or.reduce([cores[(name, 150)] for name in names])
                flags[~inside] |= 256
                tif(
                    target / (site + "-quality.tif"),
                    flags,
                    transform,
                    None,
                    "rejection bitfield (zero = valid core water)",
                )
                tif(
                    target / (site + "-temperature.tif"),
                    np.where(flags == 0, t, NODATA),
                    transform,
                    NODATA,
                    "surface skin temperature, degrees Celsius",
                )
    west, east = (result["statistics"][name] for name in ("west", "east"))
    accepted = west["sufficient"] and east["sufficient"]
    result["status"] = "accepted" if accepted else "insufficient_valid_water"
    if not accepted and min(west["cloud_fraction"], east["cloud_fraction"]) >= 0.9:
        result["status"] = "cloud_obscured"
    result["west_minus_east_c"] = (
        round(west["median_c"] - east["median_c"], 3) if accepted else None
    )
    result["artifacts"] = {f.name: sha(f) for f in sorted(target.glob("*.tif"))}
    receipt = target / "observation.json"
    previous = json.loads(receipt.read_text()) if receipt.exists() else {}
    same = all(
        previous.get(k) == result[k]
        for k in (
            "processor_sha256",
            "zones_sha256",
            "lock_sha256",
            "artifacts",
            "source",
        )
    )
    result["processed_at"] = previous.get("processed_at") if same else None
    result["processed_at"] = (
        result["processed_at"] or datetime.now(timezone.utc).isoformat()
    )
    result["first_product_available_at"] = None
    result["published_at"] = None
    save(receipt, result)
    print(entry["product"], result["status"], result["west_minus_east_c"], flush=True)
    return result


def candidates(records):
    unique = {}
    for r in records:
        if (
            r["catalog"] == "landsat-c2-l2"
            and r["level"] == "L2SP"
            and r["tier"] == "T1"
            and min(float(r[k]) for k in ("west", "east")) == 1
        ):
            acquisition = key(r)
            if (
                acquisition not in unique
                or r["product"] > unique[acquisition]["product"]
            ):
                unique[acquisition] = r
    return sorted(unique.values(), key=lambda r: r["acquired"], reverse=True)


def sample(entries):
    # Consecutive recent observations include poor weather. Historical selection uses only cloud metadata.
    chosen = entries[:12] + [r for r in entries if r["acquired"].startswith("2025")]
    for year, months in [
        (2017, (1, 2)),
        (2020, (1, 2, 12)),
        (2024, (1, 2, 12)),
        (2023, (1, 2)),
        (2018, (6, 7, 8)),
        (2024, (6, 7, 8)),
        (2022, (9, 10, 11)),
    ]:
        subset = [
            r
            for r in entries
            if int(r["acquired"][:4]) == year and int(r["acquired"][5:7]) in months
        ]
        chosen.extend(sorted(subset, key=lambda r: float(r["cloud"]))[:2])
    return list({r["product"]: r for r in chosen}.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--sample", action="store_true")
    group.add_argument("--product")
    args = parser.parse_args()
    items = candidates(list(csv.DictReader((OUT / "landsat.csv").open())))
    selected = (
        sample(items)
        if args.sample
        else [next(r for r in items if r["product"] == args.product)]
    )
    failures = []
    for entry in selected:
        try:
            process(entry)
        except (RuntimeError, ValueError, OSError) as exc:
            failures.append(
                dict(
                    product=entry["product"],
                    status="processing_failure",
                    exception=type(exc).__name__,
                )
            )
            print(
                entry["product"], "processing_failure", type(exc).__name__, flush=True
            )
    if args.sample:
        save(OUT / "processing-failures.json", failures)
    if failures:
        raise SystemExit(1)
