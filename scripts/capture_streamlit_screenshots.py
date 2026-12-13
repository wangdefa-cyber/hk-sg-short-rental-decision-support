"""Capture fresh high-DPI screenshots of the redesigned Streamlit pages for the report."""

from __future__ import annotations

import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
CHARTS = ROOT / "outputs" / "charts"
PORT = 8599
BASE_URL = f"http://127.0.0.1:{PORT}"


def _wait_for_server(timeout_s: float = 45.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{BASE_URL}/_stcore/health", timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    raise RuntimeError("Streamlit server did not become healthy in time.")


def _wait_streamlit_idle(page, extra_ms: int = 1800) -> None:
    page.wait_for_load_state("networkidle", timeout=30000)
    try:
        page.locator('[data-testid="stStatusWidget"]').wait_for(state="hidden", timeout=15000)
    except Exception:  # noqa: BLE001, S110
        pass
    page.wait_for_timeout(extra_ms)


def main() -> None:
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.port",
            str(PORT),
            "--server.headless",
            "true",
            "--browser.gatherUsageStats",
            "false",
        ],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        _wait_for_server()
        with sync_playwright() as p:
            browser = None
            for channel in ("msedge", "chrome", None):
                try:
                    kwargs = {"headless": True}
                    if channel:
                        kwargs["channel"] = channel
                    browser = p.chromium.launch(**kwargs)
                    break
                except Exception:  # noqa: BLE001, S112
                    continue
            if browser is None:
                raise RuntimeError("No Chromium/Edge/Chrome executable found for Playwright.")
            context = browser.new_context(viewport={"width": 1440, "height": 960}, device_scale_factor=2)
            page = context.new_page()

            targets = [
                ("overview", CHARTS / "12_streamlit_dashboard.png", False),
                ("supply-analysis", CHARTS / "13_streamlit_supply.png", False),
                ("demand-analysis", CHARTS / "19_streamlit_demand.png", False),
                ("decision-center", CHARTS / "14_streamlit_decision_result.png", True),
            ]
            for route, out_path, click_decision in targets:
                page.goto(f"{BASE_URL}/{route}", wait_until="domcontentloaded", timeout=30000)
                _wait_streamlit_idle(page, extra_ms=2200)
                if click_decision:
                    page.get_by_role("button", name="生成经营建议").click()
                    _wait_streamlit_idle(page, extra_ms=2500)
                page.screenshot(path=str(out_path), full_page=False)
                print(f"Captured {out_path.name} ({out_path.stat().st_size:,} bytes)")

            browser.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()

    # Also capture the redesigned standalone ECharts dashboard screenshots
    echarts_html = CHARTS / "echarts" / "dashboard.html"
    if echarts_html.exists():
        with sync_playwright() as p:
            browser = None
            for channel in ("msedge", "chrome", None):
                try:
                    kwargs = {"headless": True}
                    if channel:
                        kwargs["channel"] = channel
                    browser = p.chromium.launch(**kwargs)
                    break
                except Exception:  # noqa: BLE001, S112
                    continue
            if browser is None:
                raise RuntimeError("No Chromium/Edge/Chrome executable found for Playwright.")
            context = browser.new_context(viewport={"width": 1440, "height": 960}, device_scale_factor=2)
            page = context.new_page()
            page.goto(echarts_html.resolve().as_uri(), wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(1500)

            page.screenshot(path=str(CHARTS / "11a_echarts_top.png"), full_page=False)
            print("Captured 11a_echarts_top.png")

            page.locator("#secTrends").scroll_into_view_if_needed()
            page.wait_for_timeout(500)
            page.screenshot(path=str(CHARTS / "11c_echarts_trends.png"), full_page=False)
            print("Captured 11c_echarts_trends.png")

            page.locator("#secBottom").scroll_into_view_if_needed()
            page.wait_for_timeout(500)
            page.screenshot(path=str(CHARTS / "11d_echarts_bottom.png"), full_page=False)
            print("Captured 11d_echarts_bottom.png")

            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(300)
            page.screenshot(path=str(CHARTS / "11_echarts_dashboard.png"), full_page=True)
            print("Captured 11_echarts_dashboard.png")
            browser.close()


if __name__ == "__main__":
    main()
