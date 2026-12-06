"""Join public metadata across catalogs without counting replicas as overpasses."""

from collections import Counter, defaultdict
import calendar
import csv
from datetime import date, datetime
from statistics import median
import numpy as np
from .common import END, OUT, rows, save


def key(r):
    return (r["satellite"], r["acquired"][:10], r["path"], r["row"])


def season(month):
    return ("winter", "spring", "summer", "autumn")[(month % 12) // 3]


def intervals(dates):
    days = sorted(set(date.fromisoformat(d) for d in dates))
    gaps = [(b - a).days for a, b in zip(days, days[1:])]
    return dict(
        days=len(days),
        intervals=dict(sorted(Counter(gaps).items())),
        median_days=median(gaps) if gaps else None,
        max_days=max(gaps, default=None),
    )


def inventory_summary():
    records = list(csv.DictReader((OUT / "landsat.csv").open()))
    grouped = defaultdict(list)
    for r in records:
        grouped[key(r)].append(r)
    events = []
    for _, group in sorted(grouped.items(), key=lambda pair: pair[0][1]):
        st = next((r for r in group if r["catalog"] == "landsat-c2l2-st"), None)
        mirror = next(
            (
                r
                for r in group
                if r["catalog"] == "landsat-c2-l2" and r["level"] == "L2SP"
            ),
            None,
        )
        r = st or mirror or group[0]
        events.append(
            dict(
                acquired=r["acquired"],
                satellite=r["satellite"],
                path=r["path"],
                row=r["row"],
                thermal=bool(st or mirror),
                usgs_st=bool(st),
                mirror=bool(mirror),
                products=len(group),
                cloud=r["cloud"],
            )
        )
    rows(OUT / "opportunities.csv", events)
    thermal = [r for r in events if r["thermal"]]
    monthly = []
    for y in range(2016, int(END[:4]) + 1):
        for m in range(1, 13):
            month = f"{y}-{m:02}"
            group = [r for r in events if r["acquired"].startswith(month)]
            monthly.append(
                dict(
                    month=month,
                    acquisitions=len(group),
                    thermal=sum(r["thermal"] for r in group),
                    full_month=calendar.monthrange(y, m)[1] <= int(END[8:10])
                    or month < END[:7],
                )
            )
    rows(OUT / "months.csv", monthly)
    eco = list(csv.DictReader((OUT / "ecostress.csv").open()))
    ec = {}
    for prod, v in sorted({(r["product"], r["version"]) for r in eco}):
        group = [r for r in eco if (r["product"], r["version"]) == (prod, v)]
        ec[prod + "." + v] = dict(
            granules=len(group),
            orbits=len({r["orbit"] for r in group}),
            night_orbits=len(
                {r["orbit"] for r in group if r["illumination"] == "NIGHT"}
            ),
            first=group[0]["acquired"],
            last=group[-1]["acquired"],
        )
    summary = dict(
        cutoff=END,
        catalog_rows=dict(Counter(r["catalog"] for r in records)),
        unique=len(events),
        thermal=len(thermal),
        redundant_rows=len(records) - len(events),
        both_catalogs=sum(r["usgs_st"] and r["mirror"] for r in events),
        thermal_cloud_le20=sum(
            r["cloud"] != "" and float(r["cloud"]) <= 20 for r in thermal
        ),
        distinct_acquisition_days=len({r["acquired"][:10] for r in events}),
        years={
            y: dict(
                acquisitions=sum(
                    x["acquisitions"] for x in monthly if x["month"][:4] == y
                ),
                thermal=sum(x["thermal"] for x in monthly if x["month"][:4] == y),
            )
            for y in sorted({x["month"][:4] for x in monthly})
        },
        seasons=dict(Counter(season(int(r["acquired"][5:7])) for r in thermal)),
        ecostress=ec,
    )
    for start, end, label in [
        ("2016", "2027", "all"),
        ("2016", "2021", "2016_2020"),
        ("2022", "2027", "2022_onward"),
    ]:
        summary[label] = intervals(
            [r["acquired"][:10] for r in thermal if start <= r["acquired"] < end]
        )
    for satellite in ("landsat-8", "landsat-9"):
        lag = [
            (
                datetime.fromisoformat(r["created"])
                - datetime.fromisoformat(r["acquired"])
            ).total_seconds()
            / 86400
            for r in records
            if r["catalog"] == "landsat-c2l2-st"
            and r["acquired"] >= "2025"
            and r["satellite"] == satellite
        ]
        summary[satellite + "_usgs_created_lag_2025_onward"] = dict(
            n=len(lag),
            percentiles_10_50_90=np.round(np.percentile(lag, [10, 50, 90]), 2).tolist(),
        )
    save(OUT / "inventory-summary.json", summary)
    return summary


def measurements():
    import json

    summaries = []
    for path in sorted((OUT / "observations").glob("*/observation.json")):
        o = json.loads(path.read_text())
        s = o["statistics"]
        alt = []
        for b in (90, 150, 180):
            for d in (50, 100, 200):
                w, e = (o["sensitivity"][f"{n}/{b}/{d}"] for n in ("west", "east"))
                if w["sufficient"] and e["sufficient"]:
                    alt.append(w["median_c"] - e["median_c"])
        record = dict(
            product=o["source"]["product"],
            acquired=o["source"]["acquired"],
            season=season(int(o["source"]["acquired"][5:7])),
            status=o["status"],
            delta_c=o["west_minus_east_c"],
            valid_variants=len(alt),
            delta_min_c=round(min(alt), 3) if alt else None,
            delta_max_c=round(max(alt), 3) if alt else None,
        )
        for name in ("west", "east", "control"):
            for stat in (
                "median_c",
                "median_f",
                "valid_fraction",
                "valid_area_m2",
                "median_st_qa_K",
                "median_emis",
            ):
                record[f"{name}_{stat}"] = s[name].get(stat)
        summaries.append(record)
    rows(OUT / "measurements.csv", sorted(summaries, key=lambda x: x["acquired"]))


if __name__ == "__main__":
    inventory_summary()
    if (OUT / "observations").is_dir():
        measurements()
