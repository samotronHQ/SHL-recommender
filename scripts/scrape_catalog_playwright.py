import asyncio
import json
from pathlib import Path
from urllib.parse import urljoin

from playwright.async_api import async_playwright


BASE_URL = "https://www.shl.com"
CATALOG_URL = "https://www.shl.com/solutions/products/product-catalog/"
OUTPUT_PATH = Path("data/catalog.json")
BACKUP_PATH = Path("data/catalog_backup.json")


def infer_test_type(name: str) -> str:
    n = name.lower()
    if "opq" in n or "personality" in n:
        return "P"
    if "simulation" in n:
        return "S"
    if "verify" in n or "reasoning" in n:
        return "A"
    if "scenario" in n:
        return "B"
    if "skills" in n or "competency" in n:
        return "C"
    if "report" in n or "development" in n:
        return "D"
    return "K"


def make_keywords(name: str):
    return list(dict.fromkeys([
        w.strip().lower()
        for w in name.replace("(", " ").replace(")", " ").replace("-", " ").split()
        if len(w.strip()) > 2
    ]))


async def scrape_catalog():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        await page.goto(CATALOG_URL, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(5000)

        products = []
        seen = set()

        for page_no in range(1, 40):
            print(f"Scanning page {page_no}...")

            html = await page.content()

            # Debug save, so we can inspect if needed
            Path("debug_page.html").write_text(html, encoding="utf-8")

            anchors = await page.locator("a").all()

            for a in anchors:
                try:
                    href = await a.get_attribute("href")
                    text = (await a.inner_text()).strip()

                    if not href or not text:
                        continue

                    if "product-catalog/view" not in href:
                        continue

                    url = urljoin(BASE_URL, href)

                    if url in seen:
                        continue

                    seen.add(url)

                    products.append({
                        "name": text,
                        "url": url,
                        "test_type": infer_test_type(text),
                        "keywords": make_keywords(text)
                    })

                except Exception:
                    continue

            next_buttons = await page.locator("text=Next").all()

            if not next_buttons:
                break

            try:
                await next_buttons[-1].click()
                await page.wait_for_timeout(2000)
            except Exception:
                break

        await browser.close()
        return products


async def main():
    if OUTPUT_PATH.exists():
        BACKUP_PATH.write_text(OUTPUT_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        print("Backup saved to data/catalog_backup.json")

    products = await scrape_catalog()

    if not products:
        print("No products found. Keeping existing catalog unchanged.")
        print("A debug_page.html file was saved. Open it and search for 'Individual Test Solutions'.")
        return

    OUTPUT_PATH.write_text(json.dumps(products, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(products)} products to data/catalog.json")


if __name__ == "__main__":
    asyncio.run(main())