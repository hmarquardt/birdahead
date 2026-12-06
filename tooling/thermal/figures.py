"""Render fixed-scale figures and an offline dashboard index from measured evidence."""

from datetime import datetime
import calendar
import csv
import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
import numpy as np
import rasterio
from .common import OUT, save, sha
from .geography import geometries, project
from .analysis import season

FIG = OUT / "figures"
CMAP = plt.get_cmap("inferno").with_extremes(bad="#d9dfdf")
NORM = Normalize(0, 40, clip=True)


def outline(ax, g, **style):
    if g.geom_type in ("Polygon", "MultiPolygon"):
        outline(ax, g.boundary, **style)
    elif g.geom_type == "LineString":
        ax.plot(*g.xy, **style)
    else:
        for part in g.geoms:
            outline(ax, part, **style)


def panel(ax, obs, zones):
    path = OUT / "observations" / obs["source"]["product"] / "Gibson-temperature.tif"
    with rasterio.open(path) as ds:
        b = ds.bounds
        ax.imshow(
            ds.read(1, masked=True),
            extent=(b.left, b.right, b.bottom, b.top),
            interpolation="nearest",
            cmap=CMAP,
            norm=NORM,
        )
    outline(ax, zones["Gibson", 0], color="#465659", linewidth=1)
    for name in ("west", "east"):
        g = zones[name, 150]
        outline(ax, g, color="#008b96", linewidth=1)
        p = g.representative_point()
        ax.text(
            p.x,
            p.y,
            name.title(),
            ha="center",
            fontsize=9,
            color="white",
            bbox=dict(
                boxstyle="round,pad=.25",
                facecolor="#1a2327",
                alpha=0.8,
                edgecolor="none",
            ),
        )
    ax.text(0.03, 0.94, "N ↑", transform=ax.transAxes, fontsize=10)
    x, y = b.left + 200, b.bottom + 140
    ax.plot([x, x + 1000], [y, y], color="#1a2327", lw=3)
    ax.text(x, y + 80, "1 km", fontsize=8)
    ax.set_axis_off()
    t = datetime.fromisoformat(obs["source"]["acquired"])
    ax.set_title(f"{t:%d %b %Y · %H:%M UTC}", loc="left", fontsize=12)
    w, e = (obs["statistics"][n] for n in ("west", "east"))
    ax.text(
        0,
        -0.04,
        f"Valid core area   W {w['valid_fraction']:.0%}   E {e['valid_fraction']:.0%}",
        transform=ax.transAxes,
        fontsize=9,
    )
    ax.text(0, -0.10, obs["source"]["product"], transform=ax.transAxes, fontsize=7)


def maps(observations, name, zones):
    n = len(observations)
    fig, axes = plt.subplots(1, n, figsize=(5.7 * n, 6.2), squeeze=False)
    fig.subplots_adjust(top=0.85, bottom=0.22, left=0.04, right=0.96, wspace=0.1)
    fig.suptitle(
        "Gibson Lake  |  Surface water temperature", fontsize=16, x=0.04, ha="left"
    )
    for ax, obs in zip(axes.flat, observations):
        panel(ax, obs, zones)
    bar = fig.colorbar(
        matplotlib.cm.ScalarMappable(norm=NORM, cmap=CMAP),
        cax=fig.add_axes([0.12, 0.12, 0.76, 0.022]),
        orientation="horizontal",
        ticks=np.arange(0, 41, 5),
        extend="max",
    )
    bar.set_label("Surface temperature (°C)   ·   fixed scale", fontsize=9)
    fig.text(
        0.04,
        0.037,
        "Teal  150 m sampling cores     Gray  masked or outside cores",
        fontsize=8,
    )
    fig.text(
        0.04,
        0.012,
        "USGS Landsat Collection 2 L2SP · ST_B10  |  USGS NHD  |  WGS 84 / UTM 16N",
        fontsize=8,
    )
    fig.savefig(FIG / name, dpi=130)
    plt.close(fig)


def render():
    FIG.mkdir(exist_ok=True)
    obs = sorted(
        [
            json.loads(p.read_text())
            for p in (OUT / "observations").glob("*/observation.json")
        ],
        key=lambda j: j["source"]["acquired"],
    )
    zones = {k: project(g) for k, g in geometries().items()}
    accepted = [o for o in obs if o["status"] == "accepted"]
    for o in accepted:
        maps([o], o["source"]["product"] + ".png", zones)
    # Most recent accepted example in each meteorological season.
    winters = [
        o for o in accepted if season(int(o["source"]["acquired"][5:7])) == "winter"
    ]
    summers = [
        o for o in accepted if season(int(o["source"]["acquired"][5:7])) == "summer"
    ]
    if winters and summers:
        maps([winters[-1], summers[-1]], "winter-summer.png", zones)
    months = list(csv.DictReader((OUT / "months.csv").open()))
    grid = np.array([int(r["thermal"]) for r in months]).reshape(-1, 12)
    fig, ax = plt.subplots(figsize=(8.6, 4.8), layout="constrained")
    ax.imshow(grid, aspect="auto", cmap="Blues", vmin=0, vmax=5)
    for y, x in np.ndindex(grid.shape):
        ax.text(
            x,
            y,
            str(grid[y, x]),
            ha="center",
            va="center",
            color="white" if grid[y, x] >= 3 else "#273941",
        )
    ax.set(
        xticks=range(12),
        xticklabels=list(calendar.month_abbr)[1:],
        yticks=range(len(grid)),
        yticklabels=range(2016, 2016 + len(grid)),
        title="Gibson Lake  |  Cataloged daytime thermal opportunities",
    )
    ax.set_xlabel(
        "Distinct acquisitions across both catalogs · December 2026 through 5 December only"
    )
    fig.savefig(FIG / "calendar.png", dpi=135)
    plt.close(fig)
    fig, (ax, gx) = plt.subplots(
        2, 1, figsize=(9, 5.5), sharex=True, layout="constrained"
    )
    when = [datetime.fromisoformat(o["source"]["acquired"]) for o in accepted]
    for site, color in [
        ("west", "#a64b10"),
        ("east", "#146c80"),
        ("control", "#646551"),
    ]:
        ax.scatter(
            when,
            [o["statistics"][site].get("median_c", np.nan) for o in accepted],
            s=26,
            label="Dogwood" if site == "control" else site.title(),
            color=color,
        )
    gx.axhline(0, color="#95a2a5", lw=1)
    gx.scatter(
        when,
        [o["west_minus_east_c"] for o in accepted],
        color="#8a3a29",
        label="West minus east",
    )
    rejected = [
        datetime.fromisoformat(o["source"]["acquired"])
        for o in obs
        if o["status"] != "accepted"
    ]
    gx.plot(
        rejected,
        [0.04] * len(rejected),
        "|",
        transform=gx.get_xaxis_transform(),
        label="Rejected date",
        color="#868c91",
        markersize=8,
    )
    ax.set_title("Gibson Lake  |  Accepted overpass measurements", loc="left")
    ax.set_ylabel("Median (°C)")
    gx.set_ylabel("Difference (°C)")
    for a in (ax, gx):
        a.grid(axis="y", alpha=0.2)
        a.legend(loc="best", ncol=3, fontsize=8)
    gx.set_xlabel("Acquisition date · points show individual overpasses")
    fig.savefig(FIG / "gradient.png", dpi=140)
    plt.close(fig)
    index = []
    for o in reversed(obs):
        src = o["source"]
        index.append(
            dict(
                product=src["product"],
                acquired=src["acquired"],
                status=o["status"],
                difference=o["west_minus_east_c"],
                statistics=o["statistics"],
                source=src["item_url"],
            )
        )
    save(OUT / "scene-index.json", index)
    save(
        OUT / "figure-checksums.json",
        {p.name: sha(p) for p in sorted(FIG.glob("*.png"))},
    )


if __name__ == "__main__":
    render()
