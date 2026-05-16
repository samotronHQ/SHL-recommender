import json
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://www.shl.com"
CATALOG_URL = "https://www.shl.com/products/product-catalog/"
OUTPUT_PATH = Path("data/catalog.json")
BACKUP_PATH = Path("data/catalog_backup.json")


def infer_test_type(name: str) -> str:
    name_lower = name.lower()

    if "opq" in name_lower or "personality" in name_lower:
        return "P"
    if "simulation" in name_lower:
        return "S"
    if "verify" in name_lower or "numerical" in name_lower or "reasoning" in name_lower:
        return "A"
    if "report" in name_lower:
        return "D"
    if "scenario" in name_lower or "judgement" in name_lower:
        return "B"
    if "skills" in name_lower or "competency" in name_lower:
        return "C"

    return "K"


def make_keywords(name: str):
    clean = (
        name.lower()
        .replace("(", "")
        .replace(")", "")
        .replace("-", " ")
        .replace("/", " ")
    )

    words = [word.strip() for word in clean.split() if len(word.strip()) > 2]

    return list(dict.fromkeys(words))


def parse_individual_tests(html: str):
    soup = BeautifulSoup(html, "html.parser")

    text = soup.get_text("\n")
    if "Individual Test Solutions" not in text:
        return []

    links = soup.find_all("a", href=True)
    products = []

    for link in links:
        name = link.get_text(" ", strip=True)
        href = link["href"]

        if not name:
            continue

        if "/products/product-catalog/view/" not in href:
            continue

        url = urljoin(BASE_URL, href)

        products.append(
            {
                "name": name,
                "url": url,
                "test_type": infer_test_type(name),
                "keywords": make_keywords(name),
            }
        )

    return products


def scrape():
    all_products = []
    seen_urls = set()

    for page in range(1, 40):
        params = {
            "start": (page - 1) * 12,
            "type": "2"
        }

        print(f"Scraping page {page}...")

        response = requests.get(
            CATALOG_URL,
            params=params,
            timeout=20,
            headers={
                "User-Agent": "Mozilla/5.0"
            },
        )

        if response.status_code != 200:
            print(f"Stopped: status {response.status_code}")
            break

        products = parse_individual_tests(response.text)

        new_count = 0

        for product in products:
            if product["url"] not in seen_urls:
                seen_urls.add(product["url"])
                all_products.append(product)
                new_count += 1

        if new_count == 0:
            print("No new products found. Stopping.")
            break

        time.sleep(0.5)

    return all_products


def main():
    if OUTPUT_PATH.exists():
        BACKUP_PATH.write_text(OUTPUT_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        print("Backup saved to data/catalog_backup.json")

    products = scrape()

    if not products:
        print("Scraper found no products. Keeping existing catalog.json unchanged.")
        return

    OUTPUT_PATH.write_text(
        json.dumps(products, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"Saved {len(products)} products to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()