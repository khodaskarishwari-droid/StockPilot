import csv, io
from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, redirect, url_for, flash, Response, abort
from flask_login import login_required, current_user
from ..extensions import db
from ..models import Product, InventoryTransaction, Sale, Supplier
from ..services.inventory import change_stock, create_sale, InventoryError, reorder_advice
from ..services.analytics import top_products
from ..services.analytics import dashboard_metrics
from sqlalchemy import func
from datetime import datetime, timedelta, timezone
from ..models import SaleItem

bp=Blueprint("operations", __name__)
@bp.route("/inventory", methods=["GET", "POST"])
@login_required
def inventory():
    if request.method == "POST":
        try:
            # Validate product ID
            raw_product_id = request.form.get("product_id", "").strip()

            try:
                product_id = int(raw_product_id)
            except (ValueError, TypeError):
                raise InventoryError("Please select a valid product.")

            p = db.session.get(Product, product_id)

            if p is None:
                abort(404)

            # Validate quantity
            raw_quantity = request.form.get("quantity", "").strip()

            try:
                qty = int(raw_quantity)
            except (ValueError, TypeError):
                raise InventoryError(
                    "Quantity must be a valid whole number."
                )

            if qty <= 0:
                raise InventoryError(
                    "Quantity must be greater than zero."
                )

            mode = request.form.get("mode", "in")

            change_stock(
                p,
                qty if mode == "in" else -qty,
                current_user.id,
                "STOCK_IN" if mode == "in" else "ADJUSTMENT",
                request.form.get("note", "")
            )

            db.session.commit()
            flash("Inventory updated.", "success")

        except (ValueError, TypeError) as e:
            db.session.rollback()
            flash(str(e), "danger")

        return redirect(url_for("operations.inventory"))

    return render_template(
        "inventory/index.html",
        products=Product.query.order_by(Product.name).all(),
        transactions=InventoryTransaction.query.order_by(
            InventoryTransaction.created_at.desc()
        ).limit(30).all()
    )
@bp.route("/sales", methods=["GET", "POST"])
@login_required
def sales():
    products=Product.query.order_by(Product.name).all()
    if request.method=="POST":
        try:
            lines=[]
            for pid, qty in zip(request.form.getlist("product_id"), request.form.getlist("quantity")):
                if pid and qty: lines.append((int(pid), int(qty)))
            sale=create_sale(lines, current_user.id); flash(f"Sale {sale.reference} recorded. Total: ₹{sale.total}", "success"); return redirect(url_for("operations.sales"))
        except (ValueError, TypeError) as e: flash(str(e), "danger")
    recent=Sale.query.order_by(Sale.sold_at.desc()).limit(30).all()
    return render_template("sales/index.html", products=products, sales=recent)

@bp.get("/analytics")
@login_required
def analytics():
    rows=top_products(10)
    low=Product.query.filter(Product.quantity<=Product.reorder_level).all()
    recommendations=[]
    for p in Product.query.all():
        baseline=datetime.now(timezone.utc)-timedelta(days=30)
        units=db.session.query(func.coalesce(func.sum(SaleItem.quantity),0)).join(SaleItem.sale).filter(SaleItem.product_id==p.id, Sale.sold_at>=baseline).scalar() or 0
        count=db.session.query(func.count(Sale.id)).join(SaleItem, SaleItem.sale_id==Sale.id).filter(SaleItem.product_id==p.id).scalar() or 0
        # Use a conservative 30-day baseline only when sales history exists.
        avg=float(units)/30.0 if count else 0.0
        recommendations.append((p,reorder_advice(p,avg)))
    return render_template("analytics/index.html", top=rows, low=low, recommendations=recommendations)

@bp.get("/reports/inventory.csv")
@login_required
def inventory_csv():
    output=io.StringIO(); writer=csv.writer(output); writer.writerow(["SKU","Product","Category","Quantity","Unit","Reorder level","Cost price","Selling price"])
    for p in Product.query.order_by(Product.name): writer.writerow([p.sku,p.name,p.category,p.quantity,p.unit,p.reorder_level,p.cost_price,p.selling_price])
    return Response(output.getvalue(), mimetype="text/csv", headers={"Content-Disposition":"attachment; filename=stockpilot-inventory.csv"})

@bp.get("/api/v1/products")
@login_required
def api_products():
    return {"data":[{"id":p.id,"sku":p.sku,"name":p.name,"quantity":p.quantity,"reorder_level":p.reorder_level,"selling_price":str(p.selling_price)} for p in Product.query.order_by(Product.name)]}

@bp.get("/api/v1/summary")
@login_required
def api_summary():
    m=dashboard_metrics(); return {k:(str(v) if isinstance(v,Decimal) else v) for k,v in m.items()}
