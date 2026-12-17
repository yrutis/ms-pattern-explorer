"""Take the screenshots used in the README and in the help dialog of the app.

All pictures show the synthetic data of the mock generator, never real data.

1. Start the backend with the mock data and the frontend (see README.md).
2. Install Playwright once: ``pip install -r docs/scripts/requirements.txt && playwright install chromium``
3. Run from the repository root::

       python docs/scripts/screenshots.py --url http://localhost:8080

Writes:

- docs/images/overview.png: the whole app, with one cell selected
- services/webapp/src/assets/help/grid.png: the Pattern Explorer
- services/webapp/src/assets/help/cell.png: one cell of the Pattern Explorer, enlarged
"""

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
HELP = ROOT / "services" / "webapp" / "src" / "assets" / "help"
IMAGES = ROOT / "docs" / "images"

# Bounding box of all cells of the Pattern Explorer, and the id of the cell
# with the most pronounced pattern: among the cells with at least 10
# sequences, the largest range of the mean times the square root of the
# number of sequences. Both come from the Plotly charts of the cells: the
# title holds the number of sequences, the third trace the mean.
CELLS_JS = """() => {
  const plots = [...document.querySelectorAll('[id^="plot"]')].filter(e => /^plot\\d+_\\d+$/.test(e.id));
  const cells = plots.map(p => p.parentElement.parentElement);
  const boxes = cells.map(c => c.getBoundingClientRect());
  const box = {
    x: Math.min(...boxes.map(b => b.left)), y: Math.min(...boxes.map(b => b.top)),
    right: Math.max(...boxes.map(b => b.right)), bottom: Math.max(...boxes.map(b => b.bottom)),
  };
  let best = null, bestScore = -1;
  for (const plot of plots) {
    if (!plot.data) continue;
    const count = parseInt(plot.layout.title.text.replace('# ', ''));
    const mean = plot.data[2].y.filter(Number.isFinite);
    if (count < 10 || !mean.length) continue;
    const score = (Math.max(...mean) - Math.min(...mean)) * Math.sqrt(count);
    if (score > bestScore) { bestScore = score; best = plot.id; }
  }
  return {box, cell: best};
}"""


def wait_until_drawn(page):
    page.wait_for_selector("#plot1_1 .main-svg", timeout=60_000)
    page.wait_for_selector("#pixelChart .main-svg", timeout=60_000)
    # the cells are drawn one after the other: wait until no further cell
    # appears for a second, so that the choice of the cell sees all of them
    drawn = -1
    while True:
        page.wait_for_timeout(1000)
        now = page.evaluate("document.querySelectorAll('[id^=\"plot\"] .main-svg').length")
        if now == drawn:
            break
        drawn = now


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default="http://localhost:8080")
    args = parser.parse_args()
    HELP.mkdir(parents=True, exist_ok=True)
    IMAGES.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()

        # the whole app, with one cell selected so that its sequences are
        # marked in the overview; on a common full HD screen, where the
        # labels of the settings fit
        page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1.25)
        page.goto(args.url)
        wait_until_drawn(page)
        page.click(f"#{page.evaluate(CELLS_JS)['cell']}")
        page.wait_for_timeout(4000)
        page.screenshot(path=IMAGES / "overview.png")

        page = browser.new_page(viewport={"width": 1500, "height": 950}, device_scale_factor=2)
        page.goto(args.url)
        wait_until_drawn(page)
        found = page.evaluate(CELLS_JS)
        box = found["box"]
        page.screenshot(
            path=HELP / "grid.png",
            clip={
                "x": box["x"] - 4,
                "y": box["y"] - 4,
                "width": box["right"] - box["x"] + 8,
                "height": box["bottom"] - box["y"] + 8,
            },
        )

        page = browser.new_page(viewport={"width": 1500, "height": 950}, device_scale_factor=4)
        page.goto(args.url)
        wait_until_drawn(page)
        cell = page.evaluate(CELLS_JS)["cell"]
        page.locator(f"#{cell}").locator("xpath=../..").screenshot(path=HELP / "cell.png")

        browser.close()
    for path in (IMAGES / "overview.png", HELP / "grid.png", HELP / "cell.png"):
        print(f"{path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
