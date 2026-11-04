from decimal import Decimal
from sqlalchemy import func
from ..extensions import db
from ..models import Product, InventoryTransaction, Sale, SaleItem

class InventoryError(ValueError):
    pass

def change_stock(product: Product, delta: int, user_id: int, kind: str, note: str = ""):
    if not isinstance(delta, int) or delta == 0:
        raise InventoryError("Stock change must be a non-zero whole number.")
    new_quantity = product.quantity + delta
    if new_quantity < 0:
        raise InventoryError(f"Insufficient stock for {product.name}. Available: {product.quantity}.")
    product.quantity = new_quantity
    db.session.add(InventoryTransaction(product=product, transaction_type=kind, quantity_change=delta, note=note[:240], user_id=user_id))

def create_sale(lines, user_id: int):
    """Create all sale lines atomically. Any validation failure leaves stock unchanged."""
    if not lines:
        raise InventoryError("Add at least one product to the sale.")
    try:
        sale = Sale(reference="TEMP", created_by=user_id, total=Decimal("0.00"))
        db.session.add(sale)
        db.session.flush()
        sale.reference = f"SP-{sale.id:06d}"
        total = Decimal("0.00")
        for product_id, qty in lines:
            if not isinstance(qty, int) or qty <= 0:
                raise InventoryError("Sale quantities must be positive whole numbers.")
            product = db.session.get(Product, int(product_id))
            if product is None:
                raise InventoryError("A selected product no longer exists.")
            if product.quantity < qty:
                raise InventoryError(f"Insufficient stock for {product.name}. Available: {product.quantity}.")
            price = Decimal(product.selling_price)
            line_total = price * qty
            product.quantity -= qty
            sale.items.append(SaleItem(product=product, quantity=qty, unit_price=price, line_total=line_total))
            db.session.add(InventoryTransaction(product=product, transaction_type="SALE", quantity_change=-qty, note=f"Sale {sale.reference}", user_id=user_id))
            total += line_total
        sale.total = total
        db.session.commit()
        return sale
    except Exception:
        db.session.rollback()
        raise

def reorder_advice(product: Product, average_daily_demand: float, safety_days: int = 3):
    """Transparent reorder-point policy; not a machine-learning prediction."""
    lead_time = product.supplier.lead_time_days if product.supplier else 3
    demand = max(0.0, float(average_daily_demand))
    safety_stock = int(round(demand * max(0, safety_days)))
    reorder_point = int(round(demand * max(0, lead_time))) + safety_stock
    target_stock = int(round(demand * (max(0, lead_time) + max(0, safety_days)) * 2))
    suggested = max(0, target_stock - product.quantity)
    days_left = (product.quantity / demand) if demand > 0 else None
    return {"lead_time_days": lead_time, "average_daily_demand": round(demand, 2), "safety_stock": safety_stock,
            "reorder_point": reorder_point, "days_until_stockout": round(days_left, 1) if days_left is not None else None,
            "suggested_quantity": suggested, "needs_reorder": product.quantity <= reorder_point,
            "explanation": f"Reorder point = daily demand ({demand:.2f}) × lead time ({lead_time}) + safety stock ({safety_stock}). Target stock covers two lead-time-plus-safety periods."}
