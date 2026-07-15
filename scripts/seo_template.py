"""
HTML templates for static SEO recall pages.
"""

RECALL_PAGE_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <meta name="description" content="{meta_description}">
    <meta name="robots" content="index, follow">
    <link rel="canonical" href="{canonical_url}">

    <!-- Open Graph -->
    <meta property="og:type" content="article">
    <meta property="og:title" content="{title}">
    <meta property="og:description" content="{meta_description}">
    <meta property="og:url" content="{canonical_url}">
    <meta property="og:site_name" content="HaltSKU">
    <meta property="og:image" content="https://haltsku.com/og-image.png">

    <!-- Twitter Card -->
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{title}">
    <meta name="twitter:description" content="{meta_description}">

    <!-- JSON-LD Structured Data -->
    <script type="application/ld+json">
    {{
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": "{title}",
        "description": "{meta_description}",
        "url": "{canonical_url}",
        "publisher": {{
            "@type": "Organization",
            "name": "HaltSKU",
            "url": "https://haltsku.com"
        }}
    }}
    </script>

    <style>
        *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background-color: #0f1117;
            color: #e1e4e8;
            line-height: 1.6;
            min-height: 100vh;
        }}

        a {{ color: #58a6ff; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}

        .header {{
            background-color: #161b22;
            border-bottom: 1px solid #30363d;
            padding: 1rem 2rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }}

        .header .logo {{
            font-size: 1.5rem;
            font-weight: 700;
            color: #f0f6fc;
            letter-spacing: -0.5px;
        }}

        .header .logo span {{ color: #58a6ff; }}

        .header nav a {{
            color: #8b949e;
            margin-left: 1.5rem;
            font-size: 0.9rem;
        }}

        .header nav a:hover {{ color: #f0f6fc; text-decoration: none; }}

        .container {{
            max-width: 800px;
            margin: 0 auto;
            padding: 2rem 1.5rem 4rem;
        }}

        .breadcrumb {{
            font-size: 0.85rem;
            color: #8b949e;
            margin-bottom: 1.5rem;
        }}

        .breadcrumb a {{ color: #58a6ff; }}

        h1 {{
            font-size: 1.8rem;
            font-weight: 700;
            color: #f0f6fc;
            margin-bottom: 0.5rem;
            line-height: 1.3;
        }}

        .recall-meta {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.75rem;
            margin: 1rem 0 1.5rem;
        }}

        .badge {{
            display: inline-block;
            padding: 0.25rem 0.75rem;
            border-radius: 9999px;
            font-size: 0.8rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        .badge-risk-high {{
            background-color: rgba(248, 81, 73, 0.15);
            color: #f85149;
            border: 1px solid rgba(248, 81, 73, 0.3);
        }}

        .badge-risk-medium {{
            background-color: rgba(210, 153, 34, 0.15);
            color: #d29922;
            border: 1px solid rgba(210, 153, 34, 0.3);
        }}

        .badge-risk-low {{
            background-color: rgba(63, 185, 80, 0.15);
            color: #3fb950;
            border: 1px solid rgba(63, 185, 80, 0.3);
        }}

        .badge-info {{
            background-color: rgba(88, 166, 255, 0.1);
            color: #58a6ff;
            border: 1px solid rgba(88, 166, 255, 0.2);
        }}

        .section {{
            background-color: #161b22;
            border: 1px solid #30363d;
            border-radius: 8px;
            padding: 1.5rem;
            margin-bottom: 1.5rem;
        }}

        .section h2 {{
            font-size: 1rem;
            font-weight: 600;
            color: #f0f6fc;
            margin-bottom: 0.75rem;
            padding-bottom: 0.5rem;
            border-bottom: 1px solid #21262d;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            font-size: 0.8rem;
            color: #8b949e;
        }}

        .section p {{
            color: #c9d1d9;
            margin-bottom: 0.5rem;
        }}

        .detail-grid {{
            display: grid;
            grid-template-columns: 160px 1fr;
            gap: 0.5rem 1rem;
            font-size: 0.9rem;
        }}

        .detail-grid dt {{
            color: #8b949e;
            font-weight: 500;
        }}

        .detail-grid dd {{
            color: #c9d1d9;
        }}

        .codes-list {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            list-style: none;
        }}

        .codes-list li {{
            background-color: #0d1117;
            border: 1px solid #30363d;
            border-radius: 4px;
            padding: 0.25rem 0.5rem;
            font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
            font-size: 0.85rem;
            color: #c9d1d9;
        }}

        .cta-box {{
            background: linear-gradient(135deg, #1a2332 0%, #161b22 100%);
            border: 1px solid #1f6feb;
            border-radius: 8px;
            padding: 2rem;
            text-align: center;
            margin: 2rem 0;
        }}

        .cta-box h3 {{
            font-size: 1.2rem;
            color: #f0f6fc;
            margin-bottom: 0.75rem;
        }}

        .cta-box p {{
            color: #8b949e;
            margin-bottom: 1.25rem;
            max-width: 520px;
            margin-left: auto;
            margin-right: auto;
        }}

        .cta-button {{
            display: inline-block;
            background-color: #238636;
            color: #ffffff;
            padding: 0.75rem 2rem;
            border-radius: 6px;
            font-weight: 600;
            font-size: 0.95rem;
            transition: background-color 0.2s;
        }}

        .cta-button:hover {{
            background-color: #2ea043;
            text-decoration: none;
        }}

        .source-link {{
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            font-size: 0.9rem;
        }}

        .footer {{
            border-top: 1px solid #30363d;
            padding: 2rem;
            text-align: center;
            color: #484f58;
            font-size: 0.8rem;
        }}

        .footer a {{ color: #8b949e; }}

        @media (max-width: 640px) {{
            h1 {{ font-size: 1.4rem; }}
            .detail-grid {{ grid-template-columns: 1fr; }}
            .container {{ padding: 1.5rem 1rem; }}
        }}
    </style>
</head>
<body>
    <header class="header">
        <div class="logo">Halt<span>SKU</span></div>
        <nav>
            <a href="https://haltsku.com">Home</a>
            <a href="https://haltsku.com/recalls">Recalls</a>
            <a href="https://haltsku.com/install">Install App</a>
        </nav>
    </header>

    <main class="container">
        <div class="breadcrumb">
            <a href="https://haltsku.com">Home</a> &rsaquo;
            <a href="https://haltsku.com/recalls">Recalls</a> &rsaquo;
            {brand_or_product}
        </div>

        <h1>{h1}</h1>

        <div class="recall-meta">
            <span class="badge badge-risk-{risk_class}">{risk_level}</span>
            <span class="badge badge-info">{recall_number}</span>
            {category_badge}
            {date_badge}
        </div>

        <div class="section">
            <h2>Recall Details</h2>
            <dl class="detail-grid">
                {brand_row}
                {manufacturer_row}
                {product_row}
                {hazard_row}
                {source_row}
                {date_row}
            </dl>
        </div>

        {description_section}

        {affected_products_section}

        {codes_section}

        {images_section}

        <div class="cta-box">
            <h3>Selling this product on Shopify?</h3>
            <p>Install HaltSKU to automatically detect and block recalled products before they ship. Protect your customers and your business.</p>
            <a href="https://haltsku.com/install" class="cta-button">Install HaltSKU Free</a>
        </div>
    </main>

    <footer class="footer">
        <p>&copy; 2024 HaltSKU. Data sourced from government recall databases.</p>
        <p>
            <a href="https://haltsku.com">Home</a> &middot;
            <a href="https://haltsku.com/privacy">Privacy</a> &middot;
            <a href="https://haltsku.com/terms">Terms</a>
        </p>
    </footer>
</body>
</html>"""

SITEMAP_TEMPLATE = """\
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{urls}
</urlset>"""

SITEMAP_URL_ENTRY = """\
    <url>
        <loc>{loc}</loc>
        <lastmod>{lastmod}</lastmod>
        <changefreq>{changefreq}</changefreq>
        <priority>{priority}</priority>
    </url>"""
