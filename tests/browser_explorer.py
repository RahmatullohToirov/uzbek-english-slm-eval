"""Exercise the published or offline atlas and direct links at several widths."""

import argparse
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

LOCAL = (Path(__file__).resolve().parents[1] / "docs/index.html").as_uri()


def fits(page):
    assert page.evaluate("document.body.scrollWidth <= innerWidth")


def replication(page):
    expect(page.locator("#split")).to_have_value("replication")
    expect(page.locator(".tile")).to_have_count(1152)
    expect(page.locator(".tile.conflict")).to_have_count(27)
    expect(page.locator("#contrast")).to_contain_text("27 / 288")
    page.locator("#contrast a").first.click()
    expect(page.locator("#verbatim")).to_have_text('"A. True"')
    expect(page.locator("#matrix button")).to_have_count(4)
    expect(page.locator("#condition")).to_contain_text("Target arrangement")
    page.locator("#matrix button").nth(1).click()
    expect(page.locator("#condition")).to_contain_text("Control arrangement")
    expect(page.locator("#split")).to_have_value("replication")
    expect(page.locator("#matrix button").nth(1)).to_have_attribute(
        "aria-pressed", "true"
    )
    page.select_option("#scenario", "n09")
    page.select_option("#variants", "unknown")
    page.locator("#witness summary").click()
    expect(page.locator("#worlds")).to_contain_text("50 cm")
    expect(page.locator("#worlds")).to_contain_text("42 cm")
    page.select_option("#lang", "uz")
    expect(page.locator("#claim")).to_contain_text("Tasmaning")
    fits(page)
    page.locator("#dataset-link").click()
    expect(page.locator("#result-count")).to_contain_text("432 cases")
    page.locator("#boundary summary").click()
    expect(page.locator("#b-scene option")).to_have_count(16)
    expect(page.locator("#b-results .wrong")).to_have_count(4)
    page.select_option("#b-language", "uz")
    page.select_option("#b-scene", "b04")
    page.select_option("#b-position", "uncertain")
    expect(page.locator("#b-fact")).to_contain_text("7 yoki 9 soat")
    expect(page.locator("#b-results article")).to_have_count(2)
    fits(page)
    with page.expect_download() as download:
        page.locator("#b-export").click()
    assert (
        download.value.path().read_bytes()
        == (Path(__file__).resolve().parents[1] / "data/thresholds.jsonl").read_bytes()
    )
    page.locator("#boundary summary").click()
    if page.viewport_size["width"] == 1360:
        with page.expect_download() as full:
            page.locator("#export").click()
        exported = full.value.path().read_text(encoding="utf-8").splitlines()
        saved = (
            (Path(__file__).resolve().parents[1] / "data/paired.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
        )
        assert list(map(json.loads, exported)) == list(map(json.loads, saved))
    page.select_option("#cohort", "replication")
    page.select_option("#skill", "quantity")
    expect(page.locator(".scenario")).to_have_count(12)
    page.fill("#search", "n09")
    expect(page.locator(".scenario")).to_have_count(1)
    page.locator(".scenario summary").first.click()
    expect(page.locator(".evidence a")).to_have_count(6)
    expect(page.locator(".alternatives")).to_contain_text("50 cm")
    with page.expect_download() as pending:
        page.locator("#export").click()
    rows = [
        json.loads(s)
        for s in pending.value.path().read_text(encoding="utf-8").splitlines()
    ]
    assert len(rows) == 6
    assert {r["scenario_id"] for r in rows} == {"n09"}
    assert {r["language"] for r in rows} == {"uz", "en"}
    assert {r["label"] for r in rows} == {"supported", "refuted", "unknown"}
    page.fill("#search", "no matches for this query")
    expect(page.locator("#export")).to_be_disabled()
    page.locator("#clear").click()
    page.fill("#search", "o'rindiq")
    expect(page.locator("#result-count")).not_to_contain_text("0 scenarios")
    page.fill("#search", "n09")
    page.locator(".scenario summary").click()
    page.locator(".evidence a").last.click()
    expect(page.locator("#scenario")).to_have_value("n09")
    expect(page.locator("#lang")).to_have_value("uz")
    page.locator("#overview-link").click()
    page.select_option("#split", "pilot")
    expect(page.locator("#effects")).to_be_hidden()
    fits(page)


def check(page, url, width):
    errors = []
    requests = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: requests.append(req.url))
    page.set_viewport_size({"width": width, "height": 960})
    page.goto(url)
    assert "Uzbek–English Small Language Model Evaluation" in page.title()
    expect(page.locator("#overview-panel")).to_be_visible()
    page.evaluate("document.fonts.ready")
    if url == LOCAL:
        assert all(req.startswith("file:") for req in requests)
    requests.clear()
    fits(page)
    replication(page)
    expect(page.locator(".tile")).to_have_count(1296)
    expect(page.locator(".tile.echo")).to_have_count(467)
    expect(page.locator(".tile.conflict")).to_have_count(18)
    expect(page.locator(".band-head").first).to_contain_text("15.4%")
    page.get_by_role("button", name="Conflict").click()
    expect(page.locator("#selection-info")).to_contain_text("English 18")
    expect(page.locator(".tile:not(.muted)")).to_have_count(18)
    page.locator(".tile.conflict").first.click()
    expect(page.locator("#verbatim")).to_have_text('"A. True"')
    expect(page.locator("#outcome")).to_contain_text("Conflict")
    expect(page.locator("#verdict")).to_contain_text("Unknown")
    expect(page.locator("#expected")).to_contain_text("Expected B")
    fits(page)
    page.go_back()
    expect(page.locator("#overview-panel")).to_be_visible()
    page.select_option("#metric", "strict")
    expect(page.locator(".tile.right")).to_have_count(35)
    page.select_option("#metric", "expanded")
    expect(page.locator(".tile.right")).to_have_count(208)
    page.select_option("#metric", "forced")
    expect(page.locator(".tile.right")).to_have_count(429)
    if width < 740:
        page.locator(".map-scroll").first.evaluate("el => el.scrollLeft = 125")
        page.wait_for_function(
            "document.querySelectorAll('.map-scroll')[1].scrollLeft === 125"
        )
    page.locator(".tile").first.focus()
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowRight")
    expect(page.locator(".tile:focus")).to_have_attribute("data-index", "73")
    expect(page.locator(".tile.paired")).to_have_count(2)
    page.keyboard.press("Enter")
    expect(page.locator("#variants")).to_have_value("refuted")
    expect(page.locator("#matrix button").nth(1)).to_have_attribute(
        "aria-pressed", "true"
    )
    page.select_option("#lang", "uz")
    page.locator("#matrix button").first.click()
    page.locator("#long-answer summary").click()
    expect(page.locator("#long-outcome")).to_contain_text("62 content tokens")
    page.locator("#reset").click()
    assert page.url.endswith("#n02/uz/refuted/smol-q8/BCA/0")
    expect(page.locator("#claim")).to_contain_text("Guruhdagi")
    expect(page.locator("#first-token")).to_have_text('"Ma"')
    expect(page.locator("#matrix button")).to_have_count(9)
    expect(page.locator("#aggregate")).to_contain_text("419 times")
    expect(page.locator("#verbatim")).to_contain_text("Kichik zalda")
    expect(page.locator("#verdict")).to_contain_text("Unknown")
    expect(page.locator("#long-answer")).to_be_hidden()
    page.locator("#matrix button").nth(4).click()
    expect(page.locator("#verdict")).to_contain_text("Supported")
    page.locator("#matrix button").nth(2).click()
    expect(page.locator("#verdict")).to_contain_text("Refuted")
    assert not [r for r in requests if not r.startswith("blob:")], requests
    page.locator("#overview-link").click()
    expect(page.locator("#metric")).to_have_value("forced")
    page.locator("#inspect-link").click()
    expect(page.locator("#inspect-panel")).to_be_visible()
    page.reload()
    expect(page.locator("#matrix button").nth(2)).to_have_attribute(
        "aria-pressed", "true"
    )
    page.evaluate("document.fonts.ready")
    requests.clear()
    page.select_option("#lang", "en")
    expect(page.locator("#claim")).to_contain_text("capacity")
    page.select_option("#variants", "unknown")
    expect(page.locator("#facts")).to_contain_text("at least 25")
    page.locator("#translation-title").click()
    expect(page.locator("#translation")).to_contain_text("kamida 25")
    page.select_option("#scenario", "r06")
    for model in ("qwen-q4", "qwen-q8"):
        page.select_option("#model", model)
        assert f"/{model}/" in page.url
        expect(page.locator("#verbatim")).to_be_visible()
    fits(page)
    page.locator("#overview-link").click()
    expect(page.locator("#comparison tbody tr")).to_have_count(6)
    expect(page.locator("#model")).to_have_value("qwen-q8")
    expect(page.locator("#metric")).to_have_value("format")
    page.locator("#methods-link").click()
    expect(page.locator("#methods-panel")).to_be_visible()
    fits(page)
    page.locator("#methods-panel a").first.click()
    expect(page.locator("#long-answer")).to_be_visible()
    fits(page)
    assert not errors, errors
    assert not requests, requests


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=LOCAL)
    args = parser.parse_args()
    with sync_playwright() as p, p.chromium.launch() as browser:
        for width in (1360, 820, 390, 320):
            page = browser.new_page()
            check(page, args.url, width)
            page.close()
            print("Passed", width)
