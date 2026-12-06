"""Freeze sampling zones from hydrography alone. Coordinates in GeoJSON are lon/lat."""

import json
from shapely.geometry import shape, mapping, box, LineString, Point
from rasterio.warp import transform_geom
from .common import NHD, OUT, ZONES, fetch, save

UTM = "EPSG:32616"


def project(g, src="EPSG:4326", dst=UTM):
    return shape(transform_geom(src, dst, mapping(g)))


def water(identifier):
    query = dict(
        where=f"PERMANENT_IDENTIFIER='{identifier}'",
        outFields="GNIS_NAME,PERMANENT_IDENTIFIER,FDATE,AREASQKM",
        outSR=4326,
        f="geojson",
    )
    (feature,) = fetch(f"{NHD}/12/query", query)["features"]
    assert feature["properties"]["PERMANENT_IDENTIFIER"] == identifier
    return shape(feature["geometry"]), feature["properties"]


def build():
    lake, meta = water("155855808")
    hovey, hovey_meta = water("31920580")
    dogwood, dogwood_meta = water("53461331")
    # Trace the middle of the narrow indentation in the NHD ring. Clip at its southern tip.
    spine = [
        (-87.7640, 38.3722),
        (-87.75923, 38.36878),
        (-87.75882, 38.36066),
        (-87.75225, 38.35098),
        (-87.75171, 38.34895),
        (-87.75160, 38.34421),
    ]
    from shapely.geometry import Polygon

    west = Polygon(
        [(-87.8, 38.38), (spine[0][0], 38.38), *spine, (-87.8, spine[-1][1])]
    )
    north = box(-87.8, spine[-1][1], -87.72, 38.38)
    masks = {"west": west, "east": north.difference(west)}
    features = []

    def add(name, g, **props):
        if g.is_empty or not g.is_valid:
            raise ValueError(name)
        features.append(
            dict(
                type="Feature", properties=dict(name=name, **props), geometry=mapping(g)
            )
        )

    add("Gibson", lake, **meta)
    add("Hovey", hovey, **hovey_meta)
    add("Dogwood", dogwood, **dogwood_meta)
    realty = "https://services.arcgis.com/QVENGdaPbd4LUkLV/arcgis/rest/services/FWSInterest_Simplified_Authoritative/FeatureServer/0/query"
    (tract,) = fetch(
        realty,
        dict(
            where="UNITNAME='Cane Ridge' AND ORGCODE=31560",
            outFields="GlobalID,UNITNAME",
            outSR=4326,
            f="geojson",
        ),
    )["features"]
    add(
        "Cane Ridge management unit",
        shape(tract["geometry"]),
        source=realty,
        **tract["properties"],
    )
    add(
        "central dike",
        LineString(spine),
        basis="approximate centreline traced from NHD indentation",
    )
    add(
        "Gibson Station",
        Point(-87.76722, 38.37194),
        basis="approximate facility reference point",
    )
    for distance in (90, 150, 180):
        interior = (
            project(lake)
            .buffer(-distance)
            .difference(project(LineString(spine)).buffer(distance))
        )
        for name, mask in masks.items():
            add(
                name,
                project(interior.intersection(project(mask)), UTM, "EPSG:4326"),
                buffer_m=distance,
            )
        add(
            "control",
            project(project(dogwood).buffer(-distance), UTM, "EPSG:4326"),
            buffer_m=distance,
        )
    save(
        ZONES, dict(type="FeatureCollection", name="Gibson study v1", features=features)
    )


def geometries():
    return {
        (p["name"], p.get("buffer_m", 0)): shape(f["geometry"])
        for f in json.loads(ZONES.read_text())["features"]
        for p in [f["properties"]]
    }


def river_screen():
    bbox = "-87.78,38.42,-87.73,38.46"
    params = dict(
        geometry=bbox,
        geometryType="esriGeometryEnvelope",
        inSR=4326,
        spatialRel="esriSpatialRelIntersects",
        outFields="GNIS_NAME,GNIS_ID",
        outSR=4326,
        f="geojson",
    )
    lines = fetch(NHD + "/6/query", dict(params, where="GNIS_NAME='Wabash River'"))[
        "features"
    ]
    (area,) = fetch(
        NHD + "/9/query", dict(params, where="PERMANENT_IDENTIFIER='155858783'")
    )["features"]
    reach = shape(area["geometry"]).intersection(box(*map(float, bbox.split(","))))
    assert any(reach.intersects(shape(line["geometry"])) for line in lines)
    core = {str(n): round(project(reach).buffer(-n).area) for n in (90, 150, 180)}
    props = dict(
        name="Wabash upstream screening reach",
        nhd_area_id="155858783",
        source=NHD + "/9",
        envelope=bbox,
        core_area_m2=core,
    )
    save(
        OUT / "wabash-screen-v1.geojson",
        dict(
            type="FeatureCollection",
            features=[dict(type="Feature", properties=props, geometry=mapping(reach))],
        ),
    )


if __name__ == "__main__":
    build()
    river_screen()
