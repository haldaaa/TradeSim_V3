"""
Presenters — turn stored data into what a page needs to show.

Why this module exists
----------------------
The routes in `app/web/routes/pages.py` had started to compute things: a
company's result, the purchase price implied by a margin, how many pages a list
needs. That is not routing, and the project forbids business logic in the route
layer. It lives here instead, so a route only reads, delegates and renders.

Nothing here touches the database or the simulation. Functions take data and
return data (or SVG). That makes every one of them testable without a session,
and keeps the drawing code away from the querying code.
"""

from __future__ import annotations

from markupsafe import Markup

from app.domain.enums import TransactionType

# ---------------------------------------------------------------------------
# Écriture des nombres
# ---------------------------------------------------------------------------


def money(value: float) -> str:
    """
    103960.3 → « 103 960,30 € », en français.

    Espace fine insécable comme séparateur de milliers, virgule décimale, et
    une espace insécable avant l'euro pour que le symbole ne parte jamais seul
    à la ligne suivante.
    """
    # Caractères écrits en échappement : une espace fine et une espace insécable
    # sont invisibles dans un éditeur, et se font remplacer par erreur.
    text = f"{float(value or 0):,.2f}".replace(",", " ").replace(".", ",")
    return f"{text} €"


def quantity(value: int) -> str:
    """2429152 → « 2 429 152 » — un nombre long doit rester lisible d'un coup d'œil."""
    return f"{int(value or 0):,}".replace(",", " ")


# ---------------------------------------------------------------------------
# Listes longues
# ---------------------------------------------------------------------------

PAGE_SIZE = 50


def pagination(page: int, total: int, size: int = PAGE_SIZE) -> dict:
    """Everything a paginated list needs, page numbers kept inside the valid range."""
    pages = max(1, -(-total // size))          # ceiling division
    page = min(max(1, page), pages)
    return {
        "page": page,
        "pages": pages,
        "total": total,
        "offset": (page - 1) * size,
        "size": size,
        "has_previous": page > 1,
        "has_next": page < pages,
    }


# ---------------------------------------------------------------------------
# Transactions
# ---------------------------------------------------------------------------


def transaction_rows(transactions: list, names: dict) -> list[dict]:
    """
    One display shape for a transaction, shared by every page that lists them.

    A purchase and a sale are the same table row seen from two sides: the company
    is the buyer facing a supplier, or the seller facing the customer market.
    Naming that here once keeps the four templates identical and short.

    `company_known` exists because a company created during a game is deleted
    when that game is stopped, while its transactions stay. Without the flag the
    page would offer a link to a page that no longer exists.
    """
    rows = []
    for t in transactions:
        is_purchase = t.type == TransactionType.B2B
        company_id = t.buyer_id if is_purchase else t.seller_id
        company_name = names["companies"].get(company_id)
        supplier_name = names["suppliers"].get(t.seller_id) if is_purchase else None
        rows.append({
            "id": t.id,
            "tick_number": t.tick_number,
            "is_purchase": is_purchase,
            "kind_label": "Achat fournisseur" if is_purchase else "Vente client",
            "product_id": t.product_id,
            "product": names["products"].get(t.product_id, f"#{t.product_id}"),
            "quantity": t.quantity,
            "unit_price": t.unit_price,
            "total": round(t.quantity * t.unit_price, 2),
            "company_id": company_id,
            "company": company_name or "entreprise supprimée",
            "company_known": company_name is not None,
            # A supplier on a purchase; on a sale the buyer is the abstract
            # customer market, which has no page to link to.
            "counterparty_id": t.seller_id if is_purchase else None,
            "counterparty": (
                supplier_name or "fournisseur supprimé"
                if is_purchase else "Marché client"
            ),
        })
    return rows


def price_explanation(transaction, product, company) -> dict | None:
    """
    What a price is made of.

    On a purchase, the gap to the product's base price is the work of an event.
    On a sale, it is the seller's own margin — so the purchase price it implies
    can be worked back out. Returns None when the pieces needed are missing
    (a deleted company, an unknown product).
    """
    is_purchase = transaction.type == TransactionType.B2B

    if is_purchase and product and product.base_price:
        ratio = transaction.unit_price / product.base_price
        return {
            "kind": "purchase",
            "base_price": product.base_price,
            "ratio": round(ratio, 3),
            "is_inflated": abs(ratio - 1.0) > 0.001,
        }

    if not is_purchase and company:
        margin = company.margin_rate
        return {
            "kind": "sale",
            "margin_rate": margin,
            "implied_cost": (
                round(transaction.unit_price / (1 + margin), 2) if margin > -1 else None
            ),
        }

    return None


def company_result(sales: dict, purchases: dict, charges: dict) -> float:
    """
    Money in minus money out over the explored game.

    Not the treasury: goods still in stock have been paid for and not yet sold,
    so the two figures legitimately differ.
    """
    return round(sales["amount"] - purchases["amount"] - charges["total"], 2)


# ---------------------------------------------------------------------------
# Séries et courbes
# ---------------------------------------------------------------------------

MAX_POINTS = 60


def bucket_plan(first_tick: int | None, last_tick: int | None,
                points: int = MAX_POINTS) -> tuple[int, int, int] | None:
    """
    How to slice a tick range into at most `points` groups.

    Returns (first_tick, bucket_size, bucket_count), or None when there is
    nothing to draw.

    A long game holds tens of thousands of ticks. Drawing one point each would
    be unreadable — a 700 pixel wide chart cannot show 19 000 points — and it
    would make the database return 19 000 rows to be thrown away. Grouping
    solves both at once, which is why it happens in the query and not after.
    """
    if first_tick is None or last_tick is None:
        return None
    span = last_tick - first_tick + 1
    size = max(1, -(-span // points))
    return first_tick, size, -(-span // size)


def to_points(values: dict[int, float], first_tick: int, bucket_size: int,
              bucket_count: int, default: float | None = None) -> list:
    """
    Turn {group index: value} into [(tick, value)], groups without data taking
    `default`.

    Use None for a price — no trade means no price, and the line should break
    rather than pretend. Use 0.0 for a cash flow — no trade means no movement,
    which is a real value the running total must keep.
    """
    return [
        (first_tick + index * bucket_size, values.get(index, default))
        for index in range(bucket_count)
    ]


def cumulative(values: list[float]) -> list[float]:
    """[10, -3, 5] → [10, 7, 12]. A running total, rounded like the ledger."""
    total = 0.0
    out = []
    for value in values:
        total += value
        out.append(round(total, 2))
    return out


# --- Dessin ----------------------------------------------------------------

WIDTH, HEIGHT = 720, 190
PAD_LEFT, PAD_RIGHT, PAD_TOP, PAD_BOTTOM = 62, 14, 14, 28


def _scale(value, lo, hi, out_lo, out_hi):
    if hi == lo:
        return (out_lo + out_hi) / 2
    return out_lo + (value - lo) * (out_hi - out_lo) / (hi - lo)


def line_chart(series: list[dict], *, unit: str = "€", zero_line: bool = False) -> Markup | None:
    """
    Draw one or more lines as inline SVG.

    Server-rendered on purpose: no charting library, no file to download, no
    script to run. The page carries its own drawing, it works offline, and the
    colours come from the theme's CSS variables like everything else.

    `series` is a list of {label, color, points} where points is a list of
    (tick, value) and a value may be None — a gap, which breaks the line rather
    than inventing a segment across it.

    Returns None when there is nothing to draw, so a page can simply skip the
    whole block.
    """
    all_points = [(x, y) for s in series for x, y in s["points"] if y is not None]
    if len(all_points) < 2:
        return None

    xs = [x for x, _ in all_points]
    ys = [y for _, y in all_points]
    x_lo, x_hi = min(xs), max(xs)
    y_lo, y_hi = min(ys), max(ys)
    if zero_line:
        y_lo, y_hi = min(y_lo, 0.0), max(y_hi, 0.0)
    if y_hi == y_lo:                      # une valeur constante : on l'entoure
        y_lo, y_hi = y_lo - 1, y_hi + 1
    margin = (y_hi - y_lo) * 0.08
    y_lo, y_hi = y_lo - margin, y_hi + margin

    left, right = PAD_LEFT, WIDTH - PAD_RIGHT
    top, bottom = PAD_TOP, HEIGHT - PAD_BOTTOM

    def px(x):
        return round(_scale(x, x_lo, x_hi, left, right), 1)

    def py(y):
        return round(_scale(y, y_lo, y_hi, bottom, top), 1)

    parts: list[str] = [
        f'<svg class="chart" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'role="img" preserveAspectRatio="xMidYMid meet">'
    ]

    # Repères horizontaux : bas, milieu, haut
    for value in (y_lo + margin, (y_lo + y_hi) / 2, y_hi - margin):
        y = py(value)
        parts.append(f'<line class="chart-grid" x1="{left}" y1="{y}" x2="{right}" y2="{y}" />')
        label = f"{value:,.0f}".replace(",", " ")
        parts.append(
            f'<text class="chart-label" x="{left - 8}" y="{y + 3.5}" '
            f'text-anchor="end">{label} {unit}</text>'
        )

    if zero_line and y_lo < 0 < y_hi:
        y = py(0)
        parts.append(f'<line class="chart-zero" x1="{left}" y1="{y}" x2="{right}" y2="{y}" />')

    # Les courbes, coupées sur les trous.
    #
    # Un point isolé entre deux trous ne peut pas former de segment : il est
    # dessiné en pastille, sinon la donnée disparaîtrait sans rien dire. Le cas
    # est fréquent au début d'une partie, où les achats sont rares.
    for s in series:
        segment: list[tuple[float, float]] = []

        def flush(points, color=s["color"]):
            if len(points) > 1:
                joined = " ".join(f"{x},{y}" for x, y in points)
                parts.append(
                    f'<polyline class="chart-line" style="stroke:{color}" points="{joined}" />'
                )
            elif len(points) == 1:
                x, y = points[0]
                parts.append(
                    f'<circle class="chart-dot" style="fill:{color}" '
                    f'cx="{x}" cy="{y}" r="1.9" />'
                )

        for x, y in s["points"]:
            if y is None:
                flush(segment)
                segment = []
                continue
            segment.append((px(x), py(y)))
        flush(segment)

    # Bornes de l'axe des ticks
    parts.append(
        f'<text class="chart-label" x="{left}" y="{HEIGHT - 8}">#{x_lo}</text>'
        f'<text class="chart-label" x="{right}" y="{HEIGHT - 8}" text-anchor="end">#{x_hi}</text>'
    )
    parts.append("</svg>")

    legend = "".join(
        f'<span class="chart-key"><i style="background:{s["color"]}"></i>{s["label"]}</span>'
        for s in series
    )
    return Markup(f'{"".join(parts)}<div class="chart-legend">{legend}</div>')


def product_price_chart(purchase_points: list, sale_points: list) -> Markup | None:
    """Average purchase and sale price per group of ticks, on one grid."""
    return line_chart(
        [
            {"label": "Prix d'achat aux fournisseurs",
             "color": "var(--w-supplier)", "points": purchase_points},
            {"label": "Prix de vente au marché",
             "color": "var(--w-company)", "points": sale_points},
        ],
        unit="€",
    )


def company_result_chart(points: list) -> Markup | None:
    """Running result of a company across the game, with the break-even line."""
    return line_chart(
        [{"label": "Résultat cumulé", "color": "var(--w-company)", "points": points}],
        unit="€",
        zero_line=True,
    )
