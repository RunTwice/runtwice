"""Capture link previews from the actual guide pages with optional Playwright and Chrome.

Run from the checkout with python scripts/render_previews.py after editing a headline or table.
Only maintainers generating screenshots need Playwright. The website and CLI do not.
"""

from pathlib import Path

from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
CSS = """
body { border-top: 8px solid var(--rt-accent); }
header.wrap { position: absolute; left: 60px; top: 58px; width: auto; padding: 0; border: 0; }
header nav, .hero .actions, .hero .intro, .hero .cta, .hero .secondary, section, footer { display: none; }
.hero.wrap { width: 1080px; height: 614px; padding: 0; gap: 44px; grid-template-columns: 1fr 1fr; }
.hero.wrap > div { min-width: 0; padding-top: 20px; }
.hero .label { font-size: 16px; }
.hero h1 { font-size: 51px; line-height: 1.09; margin: 16px 0; }
.hero figure { padding: 27px; font-size: 19px; border-radius: 20px; }
.hero caption { font-size: 22px; padding: 16px 0; }
.hero th, .hero td { padding: 10px; }
.hero thead th, .hero .file, .hero figcaption { font-size: 16px; }
.hero figure:has(tr:nth-child(6)) th, .hero figure:has(tr:nth-child(6)) td { padding: 3px 10px; }
body::after { position: absolute; left: 60px; bottom: 60px; font: 18px var(--mono);
              color: var(--rt-accent); content: "runtwice.github.io/runtwice"; }
"""


def main():
    with sync_playwright() as driver:
        browser = driver.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1200, "height": 630}, color_scheme="light")
        for source in sorted(DOCS.rglob("index.html")):
            page.goto(source.as_uri())
            page.add_style_tag(content=CSS)
            page.evaluate("document.fonts.ready")
            for size in range(51, 34, -2):
                page.add_style_tag(content=f".hero h1 {{ font-size: {size}px; }}")
                box = page.locator(".hero > div").bounding_box()
                if box["y"] > 92 and box["y"] + box["height"] < 546:
                    break
            else:
                raise ValueError(f"Headline overflows the preview for {source}")
            table = page.locator("figure").bounding_box()
            if table["y"] < 12 or table["y"] + table["height"] > 618:
                raise ValueError(f"Evidence table overflows the preview for {source}")
            page.screenshot(path=source.with_name("og-image.png"))
        browser.close()


if __name__ == "__main__":
    main()
