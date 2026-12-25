"""Optional browser smoke suite. Run against a local Streamlit test server."""

import os

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROME_BIN", "/usr/bin/chromium"))
    tab = browser.new_page(viewport={"width": 1536, "height": 1050})
    for path in [
        "",
        "performance",
        "control",
        "causes",
        "cost",
        "projects",
        "actions",
        "reports",
    ]:
        tab.goto("http://127.0.0.1:8501/" + path)
        tab.wait_for_selector(
            'h1,[data-testid="stException"],[data-testid="stAlert"]', timeout=30000
        )
        if not path:
            tab.get_by_text("Delivery watch").wait_for(timeout=40000)
        tab.wait_for_timeout(1800)
        print(path, tab.locator("body").inner_text()[:300], flush=True)
        tab.screenshot(path="docs/" + (path or "overview") + ".png")
        assert tab.get_by_test_id("stException").count() == 0
        assert tab.locator("h1").count()
        if path == "reports":
            with tab.expect_download() as csv:
                tab.get_by_text("Download CSV").click()
            assert len(csv.value.path().read_text(encoding="utf-8-sig").splitlines()) == 10001
            tab.get_by_text("Prepare Excel workbook").click()
            with tab.expect_download(timeout=20000) as dl:
                tab.get_by_text("Download Excel").click(timeout=20000)
            from openpyxl import load_workbook

            w = load_workbook(open(dl.value.path(), "rb"), read_only=True)
            assert w["Inspections"].max_row == 10001
            print(w.sheetnames)
            assert (
                sum(row[15] for row in w["Inspections"].iter_rows(min_row=2, values_only=True))
                == 360286
            )
            w.close()
    browser.close()
