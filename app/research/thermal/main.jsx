import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import scenes from "../../../experiments/thermal/scene-index.json";
import chart from "../../../experiments/thermal/figures/gradient.png";
import calendar from "../../../experiments/thermal/figures/calendar.png";
import "./thermal.css";

const files = import.meta.glob("../../../experiments/thermal/figures/LC*.png", {
  eager: true, import: "default"
});
const maps = Object.fromEntries(Object.entries(files).map(([path, url]) => [path.split("/").pop().replace(".png", ""), url]));
const labels = { accepted: "Accepted", insufficient_valid_water: "Insufficient valid water", cloud_obscured: "Cloud-obscured" };
const percent = n => (n * 100).toFixed(0) + "%";
const temp = n => n == null ? "Unavailable" : n.toFixed(1) + " °C";

function Observatory() {
  const [product, setProduct] = useState(scenes.find(s => s.status === "accepted")?.product ?? scenes[0].product);
  const scene = scenes.find(s => s.product === product);
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    const refresh = () => setNow(Date.now());
    const timer = window.setInterval(refresh, 60000);
    document.addEventListener("visibilitychange", refresh);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", refresh);
    };
  }, []);
  const age = Math.floor((now - Date.parse(scene.acquired)) / 86400000);
  const date = scene.acquired.slice(0, 10);
  const values = scene.statistics;
  return <main>
    <header><span>BirdAhead</span><span>Local research · Phase 0</span></header>
    <h1>Gibson Lake</h1>
    <p className="intro">Satellite observations of the cooling reservoir’s surface water in southwestern Indiana.</p>
    <section className="toolbar"><div><label htmlFor="scene">Historical observation</label>
      <select id="scene" value={product} onChange={e => setProduct(e.target.value)}>
        {scenes.map(s => <option value={s.product} key={s.product}>{s.acquired.slice(0, 10)} · Landsat {Number(s.product.slice(2, 4))} · {labels[s.status]}</option>)}
      </select></div><p>{labels[scene.status]}<br/><small>{age} days since acquisition · {scene.acquired.slice(11, 16)} UTC</small></p></section>
    <div className="panels">
      <section className="map">{maps[product] ? <img src={maps[product]} alt={`Georeferenced surface temperatures in the Gibson Lake sampling cores on ${date}`} /> :
        <div className="empty"><h2>{labels[scene.status]}</h2><p>The two basin cores did not both meet the coverage requirement on {date}.</p></div>}</section>
      <section className="readings"><h2>Basin measurements</h2>
        <small>Historical overpass · <time dateTime={scene.acquired}>{date} at {scene.acquired.slice(11, 16)} UTC</time></small>
        <p className="delta">{scene.difference == null ? "Unavailable" : (scene.difference >= 0 ? "+" : "") + temp(scene.difference)}</p>
        <p>West minus east</p>
        <table><thead><tr><th>Sampling core</th><th>Median</th><th>Valid area</th></tr></thead><tbody>
          {[["west","West"],["east","East"],["control","Dogwood control"]].map(([key,name]) => <tr key={key}>
            <th>{name}</th><td>{temp(values[key].median_c)}</td><td>{percent(values[key].valid_fraction)}</td></tr>)}
        </tbody></table>
        <p>Median retrieval uncertainty · West {values.west.median_st_qa_K?.toFixed(1) ?? "—"} K / East {values.east.median_st_qa_K?.toFixed(1) ?? "—"} K.</p>
        <small>Pixel uncertainty describes the retrieval. The basin difference has no calibrated confidence interval.</small>
        <p><a href={scene.source}>Source scene metadata ↗</a></p>
      </section>
    </div>
    <section className="history"><h2>Observation history</h2><img src={chart} alt="Measured median temperatures and west-minus-east differences by overpass date, with rejected dates marked." /></section>
    <details><summary>Acquisition calendar</summary><img src={calendar} alt="Monthly counts of cataloged thermal acquisitions from 2016 through December 5, 2026." /></details>
    <details open><summary>Methodology and limitations</summary><p>USGS Landsat 8/9 Collection 2 Level‑2 surface temperature measures the water skin at the overpass time. We sample the interiors of USGS hydrography polygons, 150 m from shores and the central dike. Snow, cloud, shadow, near-cloud water and suspect retrievals are masked. Each core needs at least 60% usable area and 0.10 km². The 30 m grid samples an approximately 100 m thermal footprint.</p>
    <p>Dogwood Lake is a regional reference 66 km away. Weather, ice and water depth can differ. The sample includes deliberately chosen clearer scenes. Simultaneous field measurements are still needed to calibrate absolute temperatures and the basin difference.</p>
    <p>Catalog snapshot through 5 December 2026. The newest cataloged scene in this experiment was acquired on {scenes[0].acquired.slice(0,10)}. Two later USGS scenes than the latest accepted observation were unavailable from the processing mirror.</p></details>
    <footer>BirdAhead · Thermal Habitat Observatory</footer>
  </main>;
}
createRoot(document.getElementById("root")).render(<Observatory />);
