"""Bounded annual STAC searches and CMR footprint searches. No raster reads."""

import argparse
import json
from urllib.parse import urlencode
from shapely.geometry import shape
from .common import BBOX, END, OUT, PRIVATE, US, PC, fetch, rows, save
from .geography import geometries, project

COLLECTIONS = [(US, "landsat-c2l1"), (US, "landsat-c2l2-st"), (PC, "landsat-c2-l2")]
CMR = "https://cmr.earthdata.nasa.gov/search/granules.json"


def search(source, collection, start, end):
    url = (
        source
        + "/search?"
        + urlencode(
            dict(
                collections=collection, bbox=BBOX, datetime=start + "/" + end, limit=100
            )
        )
    )
    items = {}
    for _ in range(8):
        page = fetch(url)
        for feature in page["features"]:
            if feature["id"] in items:
                raise RuntimeError("repeated item during pagination")
            items[feature["id"]] = feature
        link = next((x for x in page["links"] if x["rel"] == "next"), None)
        if not link:
            if page.get("numberMatched", len(items)) != len(items):
                raise ValueError("incomplete STAC page sequence")
            return items.values()
        url = link["href"]
    raise RuntimeError("page budget exhausted")


def coverage(footprint, zone):
    return round(footprint.intersection(zone).area / zone.area, 4)


def landsat():
    zones = {name: project(g) for (name, d), g in geometries().items() if d == 150}
    zones["hovey"] = project(geometries()[("Hovey", 0)]).buffer(-150)
    all_rows = []
    for year in range(2016, int(END[:4]) + 1):
        cache = PRIVATE / f"catalog-dogwood-{year}-{END[:10]}.json"
        if cache.exists():
            all_rows.extend(json.loads(cache.read_text()))
            continue
        records = []
        for source, collection in COLLECTIONS:
            for f in search(
                source,
                collection,
                f"{year}-01-01T00:00:00Z",
                min(END, f"{year}-12-31T23:59:59Z"),
            ):
                p = f["properties"]
                if p["platform"].lower().replace("_", "-") not in {
                    "landsat-8",
                    "landsat-9",
                }:
                    continue
                g = project(shape(f["geometry"]))
                assets = f.get("assets", {})
                records.append(
                    dict(
                        scene=p["landsat:scene_id"],
                        catalog=collection,
                        item=f["id"],
                        satellite=p["platform"].lower().replace("_", "-"),
                        sensor="+".join(p["instruments"]),
                        acquired=p["datetime"],
                        created=p.get("created"),
                        path=p["landsat:wrs_path"],
                        row=p["landsat:wrs_row"],
                        level=p["landsat:correction"],
                        collection=p["landsat:collection_number"],
                        tier=p["landsat:collection_category"],
                        cloud=p.get("eo:cloud_cover"),
                        assets=" ".join(sorted(assets)),
                        source=f"{source}/collections/{collection}/items/{f['id']}",
                        product=assets.get("lwir11", {})
                        .get("href", "")
                        .split("/")[-2:-1],
                        **{k: coverage(g, v) for k, v in zones.items()},
                    )
                )
        for r in records:
            r["product"] = next(iter(r["product"]), "")
        save(cache, records)
        all_rows.extend(records)
        print(year, len(records), flush=True)
    rows(
        OUT / "landsat.csv",
        sorted(all_rows, key=lambda r: (r["acquired"], r["catalog"], r["item"])),
    )


def ecostress():
    records = []
    for product, version in [
        ("ECO_L2_LSTE", "002"),
        ("ECO_L2T_LSTE", "002"),
        ("ECO_L2T_LSTE", "003"),
    ]:
        seen = set()
        for page in range(1, 41):
            params = dict(
                short_name=product,
                version=version,
                point="-87.756,38.354",
                temporal="2016-01-01T00:00:00Z," + END,
                page_size=100,
                page_num=page,
            )
            entries = fetch(CMR, params)["feed"]["entry"]
            for e in entries:
                if e["id"] in seen:
                    raise ValueError("repeated CMR page")
                seen.add(e["id"])
                records.append(
                    dict(
                        product=product,
                        version=version,
                        id=e["producer_granule_id"],
                        cmr=e["id"],
                        acquired=e["time_start"],
                        end=e.get("time_end"),
                        illumination=e.get("day_night_flag", "UNKNOWN"),
                        orbit=next(
                            iter(e.get("orbit_calculated_spatial_domains", [])), {}
                        ).get("start_orbit_number"),
                        footprint="swath" if product == "ECO_L2_LSTE" else "tile",
                    )
                )
            if len(entries) < 100:
                break
        else:
            raise ValueError("CMR budget exhausted")
        print(product, version, len(seen), flush=True)
    rows(OUT / "ecostress.csv", records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", choices=["landsat", "ecostress"])
    globals()[parser.parse_args().source]()
