"""Verify item format, pack size and unit price against public award details."""

import re
import sys
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from lxml import html
import pandas as pd

SOURCE = "https://www.comprasestatales.gub.uy/consultas/detalle/id/"


def number(s):
    m = re.search(r"\d[\d.]*(?:,\d+)?", s)
    return float(m[0].replace(".", "").replace(",", ".")) if m else None


def norm(s):
    return " ".join(s.split()).upper()


def detail(content):
    page = html.fromstring(content)
    out = []
    for panel in page.xpath(
        '//div[contains(concat(" ",normalize-space(@class)," ")," paginator-items ")]'
    ):
        codes = panel.xpath('.//span[contains(@class,"cod-art")]/text()')
        if not any(re.search(r"\b33672\b", c) for c in codes):
            continue
        items = panel.xpath('.//span[contains(@class,"buy-item-title-small")]/text()')
        ident = re.search(r"\d+", items[0]) if items else None
        attrs = {}
        for line in panel.xpath('.//table[contains(@class,"features-table")]//tr[td]'):
            cells = line.xpath("./td")
            if len(cells) == 2:
                attrs[norm(cells[0].text_content())] = norm(cells[1].text_content())
        price = panel.xpath(
            './/li[contains(.,"Precio unitario sin impuestos:")]/following-sibling::li[1]'
        )
        qty = panel.xpath(
            './/li[normalize-space(.)="Cantidad:"]/following-sibling::li[1]'
        )
        out.append(
            (
                ident[0] if ident else "",
                attrs.get("FORMATO", ""),
                attrs.get("MEDIDA PRESENTACIÓN", ""),
                attrs.get("PRESENTACIÓN", ""),
                number(price[0].text_content()) if price else None,
                number(qty[0].text_content()) if qty else None,
            )
        )
    return out


def fetch(ocid):
    id = ocid.rsplit("-", 1)[1]
    url = SOURCE + id
    p = Path("cache", id + ".html")
    if not p.exists():
        if "--cache-only" in sys.argv:
            return ocid, url, None
        res = subprocess.run(
            [
                "curl",
                "-fsSL",
                "--max-time",
                "13",
                "--retry",
                "1",
                "--retry-max-time",
                "16",
                url,
            ],
            capture_output=True,
        )
        if res.returncode:
            return ocid, url, None
        p.write_bytes(res.stdout)
    try:
        return ocid, url, detail(p.read_text(errors="replace"))
    except (ValueError, UnicodeError):
        return ocid, url, None


if __name__ == "__main__":
    Path("cache").mkdir(exist_ok=True)
    a = pd.read_csv("raw_awards.csv", dtype={"item": str})
    a = a.sort_values("published")
    rows = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for ocid, url, dt in pool.map(fetch, a.ocid.unique()):
            for r in a[a.ocid == ocid].to_dict("records"):
                hits = [
                    x
                    for x in dt or []
                    if x[4] is not None
                    and abs(x[4] - r["actual"]) < 0.0011
                    and x[5] == r["awarded_quantity"]
                ]
                distinct = {x[1:4] for x in hits}
                hit = next(iter(distinct)) if len(distinct) == 1 else None
                rows.append(
                    {
                        **r,
                        "source": url,
                        "format": hit[0] if hit else "",
                        "size": hit[1] if hit else "",
                        "presentation": hit[2] if hit else "",
                        "check": "matched"
                        if hit
                        else "not_matched"
                        if dt is not None
                        else "unavailable",
                    }
                )
            if len(rows) % 10 == 0:
                print(len(rows), flush=True)
    df = pd.DataFrame(rows)
    df.to_csv("checked_awards.csv", index=False)
    print(
        df.groupby(["check", "format", "size", "presentation"], dropna=False)
        .size()
        .to_string()
    )
