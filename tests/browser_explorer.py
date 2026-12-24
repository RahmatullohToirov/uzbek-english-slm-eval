"""Exercise the published or offline atlas and direct links at several widths."""

import argparse
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

LOCAL = (Path(__file__).resolve().parents[1] / "docs/index.html").as_uri()


def fits(page):
    assert page.evaluate("document.body.scrollWidth <= innerWidth")


def check(page, url, width):
    errors = []
    requests = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: requests.append(req.url))
    page.set_viewport_size({"width": width, "height": 960})
    page.goto(url)
    expect(page.locator("#overview-panel")).to_be_visible()
    page.evaluate("document.fonts.ready")
    if url == LOCAL:
        assert all(req.startswith("file:") for req in requests)
    requests.clear()
    fits(page)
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
    assert not requests, requests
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
