"""Draw the design wireframes and the star-schema diagram as SVG.

design/wireframe-<page>.svg  low-fidelity layout of each report page, drawn from the
                             same grid the PBIR report uses (import into Figma:
                             File > Import, or drag the SVG onto the canvas; every
                             box and label stays an editable layer)
docs/data-model.svg          star schema: facts, dimensions, keys, relationships

Run:  python scripts/draw_docs.py
"""
from __future__ import annotations

import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import scaffold_pbip as sp  # noqa: E402

INK, MUTED, LINE, SURFACE, CARD, BLUE, ORANGE = "#1D2433", "#5B6475", "#C9CED6", "#F4F5F7", "#FFFFFF", "#2A78D6", "#EB6834"
FONT = "Segoe UI, Inter, Arial, sans-serif"

KIND = {"cardVisual": "KPI card", "lineChart": "Line chart", "clusteredBarChart": "Bar chart",
        "barChart": "Stacked bar", "columnChart": "Stacked column", "clusteredColumnChart": "Column chart",
        "tableEx": "Table", "slicer": "Slicer", "textbox": "Title"}


def text(x, y, s, size=12, color=INK, weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>')


def glyph(kind, x, y, w, h):
    """A sketchy placeholder for the visual's content."""
    g = []
    if kind == "lineChart":
        pts = [(0, .7), (.12, .6), (.25, .62), (.38, .45), (.5, .5), (.62, .35), (.75, .4), (.88, .3), (1, .32)]
        d = " ".join(f"{x + p * w:.0f},{y + q * h:.0f}" for p, q in pts)
        g.append(f'<polyline points="{d}" fill="none" stroke="{BLUE}" stroke-width="2"/>')
        g.append(f'<line x1="{x}" y1="{y + h}" x2="{x + w}" y2="{y + h}" stroke="{LINE}"/>')
    elif kind in ("clusteredBarChart", "barChart"):
        n = max(3, min(8, int(h // 22)))
        for i in range(n):
            bw = w * (0.9 - i * 0.6 / n)
            g.append(f'<rect x="{x + 60}" y="{y + i * h / n + 3}" width="{bw - 60:.0f}" height="{h / n - 8:.0f}" rx="2" fill="{BLUE}" opacity="0.85"/>')
            g.append(f'<rect x="{x}" y="{y + i * h / n + 6}" width="48" height="6" rx="3" fill="{LINE}"/>')
    elif kind in ("columnChart", "clusteredColumnChart"):
        n = 20
        for i in range(n):
            hh = h * (0.45 + 0.35 * ((i * 7) % 5) / 5)
            bx = x + i * w / n + 2
            g.append(f'<rect x="{bx:.0f}" y="{y + h - hh:.0f}" width="{w / n - 5:.0f}" height="{hh * .7:.0f}" fill="{ORANGE}" opacity="0.85"/>')
            g.append(f'<rect x="{bx:.0f}" y="{y + h - hh * .3:.0f}" width="{w / n - 5:.0f}" height="{hh * .3:.0f}" fill="{BLUE}" opacity="0.85"/>')
    elif kind == "tableEx":
        rows = int(h // 20)
        for i in range(rows):
            fill = "#E3E6EB" if i == 0 else LINE
            for c in range(5):
                g.append(f'<rect x="{x + c * w / 5:.0f}" y="{y + i * 20 + 4}" width="{w / 5 - 14:.0f}" height="7" rx="3" fill="{fill}"/>')
    return "".join(g)


def wireframe(page) -> str:
    W, H = 1280, 720
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           f'<rect width="{W}" height="{H}" fill="{SURFACE}"/>']
    for v in page.visuals:
        p, vis = v["position"], v["visual"]
        x, y, w, h, kind = p["x"], p["y"], p["width"], p["height"], vis["visualType"]
        if kind == "textbox":
            runs = [r["textRuns"][0]["value"] for r in vis["objects"]["general"][0]["properties"]["paragraphs"]]
            out.append(text(x, y + 30, runs[0], 24, INK, 600))
            out.append(text(x, y + 52, runs[1], 12, MUTED))
            continue
        if kind == "slicer":
            name = vis["objects"]["header"][0]["properties"]["text"]["expr"]["Literal"]["Value"].strip("'")
            out.append(text(x, y + 14, name, 11, MUTED))
            out.append(f'<rect x="{x}" y="{y + 22}" width="{w}" height="26" rx="4" fill="{CARD}" stroke="{LINE}"/>')
            out.append(text(x + 8, y + 40, "All", 11, MUTED))
            out.append(f'<path d="M{x + w - 18} {y + 32} l5 5 l5 -5" fill="none" stroke="{MUTED}"/>')
            continue
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{CARD}" stroke="#E3E6EB"/>')
        t = vis["visualContainerObjects"].get("title", [{}])[0].get("properties", {})
        title = t.get("text", {}).get("expr", {}).get("Literal", {}).get("Value", "").strip("'")
        if kind == "cardVisual":
            out.append(text(x + 14, y + 26, title, 13, INK, 600))
            out.append(f'<rect x="{x + 14}" y="{y + 52}" width="{w * .45:.0f}" height="26" rx="4" fill="{INK}" opacity="0.85"/>')
            out.append(f'<rect x="{x + 14}" y="{y + 92}" width="{w * .65:.0f}" height="8" rx="4" fill="{LINE}"/>')
            continue
        sub = vis["visualContainerObjects"].get("subTitle", [{}])[0].get("properties", {})
        subtitle = sub.get("text", {}).get("expr", {}).get("Literal", {}).get("Value", "").strip("'")
        out.append(text(x + 14, y + 24, title, 14, INK, 600))
        if subtitle:
            out.append(text(x + 14, y + 42, subtitle, 11, MUTED))
        out.append(text(x + w - 14, y + 24, KIND.get(kind, kind), 10, MUTED, 400, "end"))
        top = y + (58 if subtitle else 44)
        out.append(glyph(kind, x + 16, top, w - 32, y + h - 16 - top))
    out.append("</svg>")
    return "\n".join(out)


# --------------------------------------------------------------------- star schema
BOXES = {
    # name: (x, y, kind, [(column, key-marker)])
    "dim_date": (40, 40, "dim", [("date_key", "PK"), ("date", ""), ("year / quarter / month", ""),
                                 ("month_label", ""), ("in_reporting_window", "")]),
    "dim_customer": (40, 300, "dim", [("customer_key", "PK"), ("customer_unique_id", ""), ("city, state_code", ""),
                                      ("first_order_date", "")]),
    "dim_region": (40, 520, "dim", [("region_key", "PK"), ("state_code / state_name", ""), ("macro_region", ""),
                                    ("latitude / longitude", "")]),
    "fact_orders": (420, 40, "fact", [("order_line_key", "PK"), ("order_id, line_number", ""),
                                      ("order_date_key", "FK"), ("customer_key", "FK"), ("region_key", "FK"),
                                      ("product_key", "FK"), ("seller_key", "FK"), ("unit_price, freight", ""),
                                      ("est_unit_cost*", ""), ("is_cancelled", "")]),
    "fact_shipments": (420, 400, "fact", [("shipment_key", "PK"), ("order_id", ""), ("order_date_key", "FK"),
                                          ("delivered_date_key", "FK·"), ("customer_key", "FK"), ("region_key", "FK"),
                                          ("seller_key", "FK"), ("lead/handling/transit_days", ""),
                                          ("is_on_time, days_late", ""), ("review_score", "")]),
    "dim_seller": (800, 300, "dim", [("seller_key", "PK"), ("seller_id", ""), ("city, state_code", ""),
                                     ("seller_macro_region", "")]),
    "dim_product": (800, 40, "dim", [("product_key", "PK"), ("product_id", ""), ("category_key", "FK"),
                                     ("weight_g, volume_cm3", ""), ("size_band", "")]),
    "dim_category": (1140, 40, "dim", [("category_key", "PK"), ("category_name", ""), ("cost_ratio*", ""),
                                       ("target_days_cover*", "")]),
    "fact_inventory_snapshot": (1100, 400, "fact", [("snapshot_key", "PK"), ("snapshot_date_key", "FK"),
                                                    ("category_key", "FK"), ("closing_stock_value*", "")]),
}
BW, RH, HH = 300, 22, 34
EDGES = [  # (fact, dim, side hint)
    ("fact_orders", "dim_date"), ("fact_orders", "dim_customer"), ("fact_orders", "dim_region"),
    ("fact_orders", "dim_product"), ("fact_orders", "dim_seller"),
    ("fact_shipments", "dim_date"), ("fact_shipments", "dim_customer"), ("fact_shipments", "dim_region"),
    ("fact_shipments", "dim_seller"),
    ("dim_product", "dim_category"), ("fact_inventory_snapshot", "dim_category"),
    ("fact_inventory_snapshot", "dim_date"),
]


def box_h(name):
    return HH + RH * len(BOXES[name][3]) + 8


def anchor(name, toward):
    x, y, _, _ = BOXES[name]
    h = box_h(name)
    tx, ty, _, _ = BOXES[toward]
    cx, cy = x + BW / 2, y + h / 2
    if abs(tx - x) > BW / 2:
        return (x + BW if tx > x else x), cy
    return cx, (y + h if ty > y else y)


def data_model() -> str:
    W, H = 1460, 760
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           f'<rect width="{W}" height="{H}" fill="{SURFACE}"/>']
    for a, b in EDGES:
        x1, y1 = anchor(a, b)
        x2, y2 = anchor(b, a)
        dash = ""
        mx = (x1 + x2) / 2
        out.append(f'<path d="M{x1:.0f} {y1:.0f} C{mx:.0f} {y1:.0f} {mx:.0f} {y2:.0f} {x2:.0f} {y2:.0f}" '
                   f'fill="none" stroke="{MUTED}" stroke-width="1.5"{dash}/>')
        out.append(text(x1 + (6 if x2 > x1 else -6), y1 - 4, "*", 14, MUTED, 600, "start" if x2 > x1 else "end"))
        out.append(text(x2 + (-6 if x2 > x1 else 6), y2 - 4, "1", 11, MUTED, 600, "end" if x2 > x1 else "start"))
    for name, (x, y, kind, cols) in BOXES.items():
        h = box_h(name)
        head = BLUE if kind == "fact" else "#3B4456"
        out.append(f'<rect x="{x}" y="{y}" width="{BW}" height="{h}" rx="8" fill="{CARD}" stroke="#D5D9E0"/>')
        out.append(f'<path d="M{x} {y + 8} a8 8 0 0 1 8 -8 h{BW - 16} a8 8 0 0 1 8 8 v{HH - 8} h-{BW} z" fill="{head}"/>')
        out.append(text(x + 12, y + 22, name, 14, "#FFFFFF", 600))
        out.append(text(x + BW - 12, y + 22, "FACT" if kind == "fact" else "DIM", 10, "#FFFFFF", 400, "end"))
        for i, (col, mark) in enumerate(cols):
            cy = y + HH + 16 + i * RH
            out.append(text(x + 12, cy, col, 12, INK))
            if mark:
                out.append(text(x + BW - 12, cy, mark, 10, BLUE if mark == "PK" else MUTED, 600, "end"))
    out.append(text(40, H - 40, "* simulated (Olist has no cost or stock data).   FK· = inactive relationship in Power BI, "
                                "used with USERELATIONSHIP.   dim_product → dim_category is the one snowflake link.",
                    12, MUTED))
    out.append(text(40, H - 20, "Grain: fact_orders = order line · fact_shipments = order · fact_inventory_snapshot = "
                                "category × month end", 12, MUTED))
    out.append("</svg>")
    return "\n".join(out)


def style_guide() -> str:
    """Colours, type scale, layout grid and card anatomy used by every page."""
    W, H = 1280, 720
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           f'<rect width="{W}" height="{H}" fill="{SURFACE}"/>',
           text(24, 44, "Style guide", 24, INK, 600),
           text(24, 66, "Supply-Chain KPI Dashboard · 1280 × 720 canvas · Segoe UI", 12, MUTED)]
    # colours
    out.append(text(24, 110, "Colour", 14, INK, 600))
    swatches = [("Ink", INK, "text, values"), ("Muted", MUTED, "labels, axes"), ("Surface", SURFACE, "page"),
                ("Card", CARD, "visual background"), ("Series 1", BLUE, "main measure"),
                ("Series 2", ORANGE, "second measure"), ("Comparison", "#A3A9B5", "prior year, target"),
                ("Alert", "#E34948", "failed checks")]
    for i, (name, hex_, use) in enumerate(swatches):
        x = 24 + (i % 4) * 150
        y = 126 + (i // 4) * 104
        out.append(f'<rect x="{x}" y="{y}" width="132" height="52" rx="6" fill="{hex_}" stroke="#D5D9E0"/>')
        out.append(text(x, y + 70, name, 12, INK, 600))
        out.append(text(x, y + 86, f"{hex_.upper()} · {use}", 10, MUTED))
    out.append(text(24, 350, "Categorical order is fixed (blue, orange, aqua, yellow, …) and colour-blind checked; "
                             "status red is used only for failures.", 11, MUTED))
    # type scale
    out.append(text(680, 110, "Type", 14, INK, 600))
    ty = [("Page title", 24, 600, "18 pt Semibold"), ("Visual title", 14, 600, "11 pt Semibold"),
          ("KPI value", 26, 600, "20 pt Semibold"), ("Label / subtitle", 12, 400, "9–10 pt Regular"),
          ("Table / axis", 11, 400, "9 pt Regular")]
    y = 140
    for name, size, wt, spec in ty:
        out.append(text(680, y + size * 0.8, name, size, INK, wt))
        out.append(text(1000, y + size * 0.8, spec, 11, MUTED))
        y += size + 22
    # grid
    out.append(text(24, 400, "Layout grid", 14, INK, 600))
    gx, gy, s = 24, 414, 0.42
    out.append(f'<rect x="{gx}" y="{gy}" width="{1280 * s:.0f}" height="{720 * s:.0f}" fill="{CARD}" stroke="#D5D9E0"/>')
    for i in range(6):
        out.append(f'<rect x="{gx + (24 + i * 210) * s:.0f}" y="{gy + 78 * s:.0f}" width="{194 * s:.0f}" '
                   f'height="{136 * s:.0f}" fill="{BLUE}" opacity="0.18"/>')
    for x, y, w, h in [(24, 226, 812, 238), (852, 226, 404, 470), (24, 474, 812, 222)]:
        out.append(f'<rect x="{gx + x * s:.0f}" y="{gy + y * s:.0f}" width="{w * s:.0f}" height="{h * s:.0f}" '
                   f'fill="{ORANGE}" opacity="0.15"/>')
    out.append(text(600, 440, "24 px outer margin, 16 px gutter", 12, INK))
    out.append(text(600, 460, "Row 1 · header + slicers (y 6–78)", 12, MUTED))
    out.append(text(600, 478, "Row 2 · 6 KPI cards, 194 × 136", 12, MUTED))
    out.append(text(600, 496, "Row 3 · trend chart 812 wide + ranking chart 404 wide", 12, MUTED))
    out.append(text(600, 514, "Row 4 · detail table", 12, MUTED))
    # card anatomy
    out.append(text(980, 440, "KPI card", 14, INK, 600))
    cx, cy = 980, 456
    out.append(f'<rect x="{cx}" y="{cy}" width="194" height="136" rx="8" fill="{CARD}" stroke="#E3E6EB"/>')
    out.append(text(cx + 14, cy + 26, "On-time delivery", 13, INK, 600))
    out.append(text(cx + 28, cy + 80, "93.2%", 26, INK, 600))
    out.append(text(cx + 28, cy + 104, "+0.2 pp vs 93% target", 10, MUTED))
    out.append(text(cx, cy + 156, "title = metric · value · comparison line", 10, MUTED))
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    (ROOT / "design").mkdir(exist_ok=True)
    (ROOT / "design" / "style-guide.svg").write_text(style_guide(), encoding="utf-8")
    (ROOT / "design").mkdir(exist_ok=True)
    for i, page in enumerate(sp.build_pages(), 1):
        (ROOT / "design" / f"wireframe-{i:02d}-{page.name}.svg").write_text(wireframe(page), encoding="utf-8")
    (ROOT / "docs" / "data-model.svg").write_text(data_model(), encoding="utf-8")
    print("wrote design/wireframe-*.svg and docs/data-model.svg")
