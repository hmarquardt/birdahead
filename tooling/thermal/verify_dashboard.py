"""Check the built research dashboard in local Chrome. Run with uv run --with playwright."""

import hashlib
import json
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import sync_playwright, expect

from .common import OUT, PRIVATE


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def verify():
    directory = PRIVATE / "dashboard"
    if not (directory / "index.html").is_file():
        raise FileNotFoundError("Build app/research/thermal first")
    records = [
        json.loads(path.read_text())
        for path in OUT.glob("observations/*/observation.json")
    ]
    records.sort(key=lambda record: record["source"]["acquired"], reverse=True)
    checksums = json.loads((OUT / "figure-checksums.json").read_text())
    reference = datetime(2026, 12, 5, 18, tzinfo=timezone.utc)
    latest = next(r for r in records if r["status"] == "accepted")
    with ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(QuietHandler, directory=directory)
    ) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(channel="chrome")
                page = browser.new_page(viewport={"width": 1280, "height": 880})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.clock.install(time=reference)
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                select = page.get_by_label("Historical observation")
                expect(select).to_have_value(latest["source"]["product"])
                expect(select.locator("option")).to_have_count(len(records))
                for record in records:
                    src = record["source"]
                    select.select_option(src["product"])
                    age = (reference - datetime.fromisoformat(src["acquired"])).days
                    expect(page.locator(".toolbar small")).to_contain_text(
                        f"{age} days since acquisition"
                    )
                    expect(page.locator(".readings time")).to_have_text(
                        src["acquired"][:10] + " at " + src["acquired"][11:16] + " UTC"
                    )
                    expect(page.locator(".readings a")).to_have_attribute(
                        "href", src["item_url"]
                    )
                    for i, name in enumerate(("west", "east", "control")):
                        median = record["statistics"][name].get("median_c")
                        value = (
                            "Unavailable"
                            if median is None
                            else page.evaluate('n => n.toFixed(1) + " °C"', median)
                        )
                        expect(
                            page.locator("tbody tr").nth(i).locator("td").first
                        ).to_have_text(value)
                    image = page.locator(".map img")
                    if record["status"] == "accepted":
                        delta = page.evaluate(
                            'n => (n >= 0 ? "+" : "") + n.toFixed(1) + " °C"',
                            record["west_minus_east_c"],
                        )
                        expect(page.locator(".delta")).to_have_text(delta)
                        image.evaluate("e => e.decode()")
                        body = page.request.get(image.evaluate("e => e.src")).body()
                        assert (
                            hashlib.sha256(body).hexdigest()
                            == checksums[src["product"] + ".png"]
                        )
                    else:
                        expect(image).to_have_count(0)
                        expect(page.locator(".delta")).to_have_text("Unavailable")
                        expect(page.locator(".empty")).to_contain_text(
                            src["acquired"][:10]
                        )
                select.select_option(latest["source"]["product"])
                page.clock.fast_forward(86400000)
                age = (
                    reference - datetime.fromisoformat(latest["source"]["acquired"])
                ).days + 1
                expect(page.locator(".toolbar small")).to_contain_text(
                    f"{age} days since acquisition"
                )
                page.get_by_text("Acquisition calendar", exact=True).click()
                for image in page.locator("img").all():
                    image.evaluate("e => e.decode()")
                expect(page.locator("details").last).to_contain_text(
                    "100 m thermal footprint"
                )
                expect(page.locator(".readings")).to_contain_text(
                    "no calibrated confidence interval"
                )
                for width in (1280, 768, 390, 320):
                    page.set_viewport_size({"width": width, "height": 844})
                    for entry in (latest, records[0]):
                        select.select_option(entry["source"]["product"])
                        assert page.evaluate(
                            "document.documentElement.scrollWidth <= innerWidth"
                        )
                assert not errors, errors
                print(
                    f"Chrome {browser.version}: verified {len(records)} selections, archive age rollover and four layouts"
                )
                browser.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    verify()
