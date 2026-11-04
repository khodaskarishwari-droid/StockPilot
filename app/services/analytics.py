
from datetime import datetime, timedelta, timezone

from sqlalchemy import func

from ..extensions import db
from ..models import Sale, SaleItem, Product


def dashboard_metrics():
    products = Product.query.all()

    revenue = (
        db.session.query(func.coalesce(func.sum(Sale.total), 0))
        .scalar()
    )

    sales_count = Sale.query.count()

    inventory_value = sum(
        (p.cost_price or 0) * p.quantity
        for p in products
    )

    return {
        "product_count": len(products),
        "units_in_stock": sum(p.quantity for p in products),
        "low_stock_count": sum(
            p.quantity <= p.reorder_level for p in products
        ),
        "revenue": revenue,
        "sales_count": sales_count,
        "inventory_value": inventory_value,
    }


def top_products(limit=5):
    return (
        db.session.query(
            Product.name,
            func.sum(SaleItem.quantity).label("units"),
            func.sum(SaleItem.line_total).label("revenue"),
        )
        .join(SaleItem)
        .group_by(Product.id)
        .order_by(func.sum(SaleItem.quantity).desc())
        .limit(limit)
        .all()
    )


def daily_sales(days=7):
    """
    Return revenue for every day in the requested period.

    Days without sales are included with a revenue value of 0.
    Dates use UTC to match the timestamps stored in the database.
    """

    days = max(1, int(days))

    today = datetime.now(timezone.utc).date()
    start_day = today - timedelta(days=days - 1)

    start_datetime = datetime.combine(
        start_day,
        datetime.min.time(),
        tzinfo=timezone.utc,
    )

    end_datetime = datetime.combine(
        today + timedelta(days=1),
        datetime.min.time(),
        tzinfo=timezone.utc,
    )

    rows = (
        db.session.query(
            func.date(Sale.sold_at),
            func.sum(Sale.total),
        )
        .filter(
            Sale.sold_at >= start_datetime,
            Sale.sold_at < end_datetime,
        )
        .group_by(func.date(Sale.sold_at))
        .all()
    )

    recorded_sales = {
        str(day): float(total or 0)
        for day, total in rows
    }

    # Generate every date, including days without sales.
    result = {}

    for offset in range(days):
        current_day = start_day + timedelta(days=offset)
        date_key = current_day.isoformat()

        result[date_key] = recorded_sales.get(date_key, 0.0)

    return result
