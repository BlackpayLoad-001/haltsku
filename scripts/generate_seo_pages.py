"""
Generate static HTML pages for recall records (SEO).

Connects to the database, queries active RecallRecord entries,
and writes one HTML file per recall plus a sitemap.xml.

Run:
    python -m scripts.generate_seo_pages
"""

from __future__ import annotations

import asyncio
import os
import re
from datetime import datetime, timezone
from html import escape
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from backend.app.core.database import db_manager
from backend.app.models.recall import RecallRecord

from scripts.seo_template import RECALL_PAGE_TEMPLATE, SITEMAP_TEMPLATE, SITEMAP_URL_ENTRY

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_URL = "https://haltsku.com"
OUT_DIR = Path(r"E:\HaltSKU\out")
RECALLS_DIR = OUT_DIR / "recalls"
SITEMAP_PATH = OUT_DIR / "sitemap.xml"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def slugify(text: str) -> str:
    """Convert text to a URL-friendly slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-+", "-", text)
    return text.strip("-")[:80]


def escape_html(text: str | None) -> str:
    """Return HTML-escaped text, or empty string for None."""
    return escape(text) if text else ""


def format_date(dt: datetime | None) -> str:
    if dt is None:
        return ""
    return dt.strftime("%B %d, %Y")


def format_iso_date(dt: datetime | None) -> str:
    if dt is None:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return dt.strftime("%Y-%m-%d")


def risk_class(level: str) -> str:
    level = (level or "").lower()
    if level in ("high", "critical"):
        return "high"
    if level in ("low",):
        return "low"
    return "medium"


def codes_list_html(label: str, codes: list | None) -> str:
    if not codes:
        return ""
    items = "".join(f"<li>{escape(str(c))}</li>" for c in codes)
    return f"""
            <div class="section">
                <h2>{escape(label)}</h2>
                <ul class="codes-list">{items}</ul>
            </div>"""


def build_detail_row(label: str, value: str | None) -> str:
    if not value:
        return ""
    return f"                <dt>{escape(label)}</dt>\n                <dd>{escape(value)}</dd>"


def build_codes_section(recall: RecallRecord) -> str:
    parts: list[str] = []
    parts.append(codes_list_html("UPC Codes", recall.upc_codes))
    parts.append(codes_list_html("GTIN Codes", recall.gtin_codes))
    parts.append(codes_list_html("EAN Codes", recall.ean_codes))
    parts.append(codes_list_html("ASIN Codes", recall.asin_codes))
    parts.append(codes_list_html("SKU Codes", recall.sku_codes))
    parts.append(codes_list_html("Model Numbers", recall.model_numbers))
    parts.append(codes_list_html("Serial Numbers", recall.serial_numbers))
    return "\n".join(p for p in parts if p)


def build_images_section(recall: RecallRecord) -> str:
    if not recall.images_relations:
        return ""
    imgs = []
    for img in recall.images_relations:
        alt = escape(img.alt_text or f"{recall.brand or ''} {recall.product_name or ''} recall image")
        imgs.append(f'            <img src="{escape(img.url)}" alt="{alt}" style="max-width:100%;border-radius:4px;margin-bottom:0.5rem;">')
    return f"""
        <div class="section">
            <h2>Product Images</h2>
            {''.join(chr(10) + i for i in imgs)}
        </div>"""


def generate_recall_html(recall: RecallRecord, canonical_base: str) -> tuple[str, str]:
    """Return (filename, html_content) for a single recall."""
    brand = recall.brand or "Unknown Brand"
    product = recall.product_name or "Product"
    recall_num = recall.recall_number or "N/A"
    risk = (recall.risk_level or "medium").title()
    rc = risk_class(recall.risk_level)

    title = f"{brand} {recall.product_name or ''} Recall - {recall_num} | HaltSKU".strip()
    if " Recall  " in title:
        title = title.replace(" Recall  ", " Recall ")

    h1 = f"{brand} {recall.product_name or ''} Recall".strip()
    if " Recall " in h1 and h1.endswith(" Recall"):
        pass

    slug = f"{slugify(brand)}-{slugify(product)}"
    canonical_url = f"{canonical_base}/{slug}.html"

    # Meta description (max ~160 chars)
    desc_short = recall.description[:150].rsplit(" ", 1)[0] if recall.description else f"Recall information for {brand} {product}"
    meta_desc = f"{brand} {product} recall {recall_num}. {desc_short}".strip()
    if len(meta_desc) > 160:
        meta_desc = meta_desc[:157] + "..."

    # Detail rows
    detail_rows = "\n".join(filter(None, [
        build_detail_row("Brand", brand),
        build_detail_row("Manufacturer", recall.manufacturer),
        build_detail_row("Product", recall.product_name),
        build_detail_row("Hazard", recall.hazard),
        build_detail_row("Source", recall.source.name if recall.source else None),
        build_detail_row("Recalled", format_date(recall.recalled_at)),
    ]))

    # Description
    description_section = ""
    if recall.description:
        paragraphs = recall.description.split("\n")
        p_html = "".join(f"<p>{escape(p.strip())}</p>" for p in paragraphs if p.strip())
        description_section = f"""
        <div class="section">
            <h2>Description</h2>
            {p_html}
        </div>"""

    # Affected products / corrective action
    affected_section = ""
    if recall.corrective_action:
        affected_section = f"""
        <div class="section">
            <h2>Corrective Action</h2>
            <p>{escape(recall.corrective_action)}</p>
        </div>"""

    # Category badge
    cat_badge = ""
    if recall.category:
        cat_badge = f'<span class="badge badge-info">{escape(recall.category)}</span>'

    # Date badge
    date_badge = ""
    if recall.recalled_at:
        date_badge = f'<span class="badge badge-info">{escape(format_date(recall.recalled_at))}</span>'

    # Source link row
    source_row = ""
    if recall.source_url:
        source_row = f'                <dt>Source</dt>\n                <dd><a href="{escape(recall.source_url)}" target="_blank" rel="noopener" class="source-link">View government notice &rarr;</a></dd>'

    html = RECALL_PAGE_TEMPLATE.format(
        title=escape(title),
        meta_description=escape(meta_desc),
        canonical_url=escape(canonical_url),
        h1=escape(h1),
        risk_level=escape(risk),
        risk_class=rc,
        recall_number=escape(recall_num),
        brand_or_product=escape(brand),
        category_badge=cat_badge,
        date_badge=date_badge,
        brand_row=build_detail_row("Brand", brand),
        manufacturer_row=build_detail_row("Manufacturer", recall.manufacturer),
        product_row=build_detail_row("Product", recall.product_name),
        hazard_row=build_detail_row("Hazard", recall.hazard),
        source_row=source_row,
        date_row=build_detail_row("Recalled", format_date(recall.recalled_at)),
        description_section=description_section,
        affected_products_section=affected_section,
        codes_section=build_codes_section(recall),
        images_section=build_images_section(recall),
    )

    filename = f"{slug}.html"
    return filename, html


def generate_sitemap(recall_files: list[tuple[str, datetime | None]]) -> str:
    """Build sitemap.xml content."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    entries = [SITEMAP_URL_ENTRY.format(
        loc=f"{BASE_URL}",
        lastmod=now,
        changefreq="weekly",
        priority="1.0",
    )]

    for filename, recalled_at in recall_files:
        loc = f"{BASE_URL}/recalls/{filename}"
        lastmod = format_iso_date(recalled_at)
        entries.append(SITEMAP_URL_ENTRY.format(
            loc=loc,
            lastmod=lastmod,
            changefreq="monthly",
            priority="0.8",
        ))

    return SITEMAP_TEMPLATE.format(urls="\n".join(entries))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

async def main() -> None:
    print("Initializing database connection...")
    await db_manager.initialize()

    try:
        RECALLS_DIR.mkdir(parents=True, exist_ok=True)
        SITEMAP_PATH.parent.mkdir(parents=True, exist_ok=True)

        print("Querying active recall records...")
        async with db_manager.session() as session:
            result = await session.execute(
                select(RecallRecord)
                .where(RecallRecord.is_active == True)  # noqa: E712
                .options(
                    selectinload(RecallRecord.source),
                    selectinload(RecallRecord.images_relations),
                )
                .order_by(RecallRecord.recalled_at.desc())
            )
            recalls = list(result.scalars().all())

        print(f"Found {len(recalls)} active recall records.")

        generated: list[tuple[str, datetime | None]] = []

        for recall in recalls:
            filename, html = generate_recall_html(recall, f"{BASE_URL}/recalls")
            filepath = RECALLS_DIR / filename
            filepath.write_text(html, encoding="utf-8")
            generated.append((filename, recall.recalled_at))
            brand = recall.brand or "Unknown"
            product = recall.product_name or "product"
            print(f"  Generated: {filename}  ({brand} {product})")

        print(f"\nGenerating sitemap at {SITEMAP_PATH}...")
        sitemap_content = generate_sitemap(generated)
        SITEMAP_PATH.write_text(sitemap_content, encoding="utf-8")

        print(f"Done. Generated {len(generated)} recall pages + sitemap.xml")
        print(f"  Pages: {RECALLS_DIR}")
        print(f"  Sitemap: {SITEMAP_PATH}")

    finally:
        await db_manager.dispose()


if __name__ == "__main__":
    asyncio.run(main())
