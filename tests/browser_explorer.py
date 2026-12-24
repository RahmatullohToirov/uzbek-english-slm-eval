"""Exercise the deployed or local study with Chromium at several screen sizes."""

import argparse
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

LOCAL = (Path(__file__).resolve().parents[1] / "docs/index.html").as_uri()


def check(page, url, width):
    errors = []
    requests = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: requests.append(req.url))
    page.set_viewport_size({"width": width, "height": 960})
    page.goto(url)
    if url == LOCAL:
        assert all(req.startswith("file:") for req in requests)
    requests.clear()
    expect(page.locator("#claim")).to_contain_text("Guruhdagi")
    expect(page.locator(".chosen .badge")).to_have_text("A")
    expect(page.locator("#first-token code")).to_have_text('"Ma"')
    expect(page.locator("#matrix button")).to_have_count(9)
    expect(page.locator("#aggregate-text")).to_contain_text("419 times")
    page.locator('#layout [data-value="BCA"]').click()
    expect(page.locator(".choice").nth(2)).to_have_class("choice chosen")
    expect(page.locator("#verdict")).to_contain_text("Unknown")
    page.locator("#rotate").click()
    expect(page.locator("#verdict")).to_contain_text("Supported")
    page.locator("#matrix button").nth(2).click()
    expect(page.locator("#verdict")).to_contain_text("Refuted")
    expect(page.locator(".choice").nth(1)).to_have_class("choice chosen")
    page.reload()
    expect(page.locator("#matrix button").nth(2)).to_have_attribute(
        "aria-pressed", "true"
    )
    requests.clear()
    page.locator("#lang [data-value=en]").click()
    expect(page.locator("#claim")).to_contain_text("capacity")
    page.locator("#variants [data-value=unknown]").click()
    expect(page.locator("#facts")).to_contain_text("at least 25")
    page.locator("#translation-title").click()
    expect(page.locator("#translation")).to_contain_text("kamida 25")
    page.locator("#next").click()
    expect(page.locator("#scenario")).to_have_value("n03")
    page.locator("#prev").click()
    expect(page.locator("#scenario")).to_have_value("n02")
    page.select_option("#scenario", "r06")
    page.select_option("#model", "qwen-q4")
    expect(page.locator("#scope")).to_contain_text("Qwen2.5 0.5B Q4")
    page.select_option("#model", "qwen-q8")
    expect(page.locator("#scope")).to_contain_text("Qwen2.5 0.5B Q8")
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    page.locator("#reset").click()
    expect(page.locator("#model")).to_have_value("smol-q8")
    expect(page.locator("#scenario")).to_have_value("n02")
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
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
