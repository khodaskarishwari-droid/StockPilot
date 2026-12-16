from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from sqlalchemy import or_
from ..extensions import db
from ..models import Product, Supplier, InventoryTransaction

bp = Blueprint("products", __name__, url_prefix="/products")

def parse_product(form):
    name, sku = form.get("name", "").strip(), form.get("sku", "").strip().upper()
    try:
        cost, price = Decimal(form.get("cost_price", "0")), Decimal(form.get("selling_price", "0"))
        qty, reorder = int(form.get("quantity", "0")), int(form.get("reorder_level", "5"))
        supplier_id = int(form.get("supplier_id")) if form.get("supplier_id") else None
    except (ValueError, InvalidOperation): raise ValueError("Enter valid numeric values for price and quantity.")
    if not name or not sku or len(sku) > 40: raise ValueError("Product name and SKU are required.")
    if cost < 0 or price < 0 or qty < 0 or reorder < 0: raise ValueError("Prices and quantities cannot be negative.")
    return dict(name=name, sku=sku, category=form.get("category", "General").strip() or "General", unit=form.get("unit", "units").strip() or "units", cost_price=cost, selling_price=price, quantity=qty, reorder_level=reorder, supplier_id=supplier_id)

@bp.get("/")
@login_required
def index():
    q=request.args.get("q", "").strip(); query=Product.query
    if q: query=query.filter(or_(Product.name.ilike(f"%{q}%"), Product.sku.ilike(f"%{q}%"), Product.category.ilike(f"%{q}%")))
    products=query.order_by(Product.name).all()
    return render_template("products/index.html", products=products, q=q)

@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    suppliers=Supplier.query.order_by(Supplier.name).all()
    if request.method == "POST":
        try:
            data=parse_product(request.form)
            if Product.query.filter_by(sku=data["sku"]).first(): raise ValueError("That SKU is already in use.")
            p=Product(**data); db.session.add(p); db.session.flush()
            if p.quantity: db.session.add(InventoryTransaction(product=p, transaction_type="OPENING", quantity_change=p.quantity, note="Opening stock", user_id=current_user.id))
            db.session.commit(); flash("Product created successfully.", "success"); return redirect(url_for("products.index"))
        except ValueError as e: db.session.rollback(); flash(str(e), "danger")
    return render_template("products/form.html", product=None, suppliers=suppliers)

@bp.route("/<int:product_id>/edit", methods=["GET", "POST"])
@login_required
def edit(product_id):
    p = db.session.get(Product, product_id)

    if p is None:
        abort(404)

    suppliers = Supplier.query.order_by(Supplier.name).all()
    if request.method == "POST":
        try:
            data=parse_product(request.form)
            duplicate=Product.query.filter(Product.sku==data["sku"], Product.id!=p.id).first()
            if duplicate: raise ValueError("That SKU is already in use.")
            old=p.quantity
            for key,value in data.items():
                if key != "quantity": setattr(p,key,value)
            delta=data["quantity"]-old
            if delta:
                p.quantity=data["quantity"]
                db.session.add(InventoryTransaction(product=p, transaction_type="ADJUSTMENT", quantity_change=delta, note="Quantity changed from product edit", user_id=current_user.id))
            db.session.commit(); flash("Product updated.", "success"); return redirect(url_for("products.index"))
        except ValueError as e: db.session.rollback(); flash(str(e), "danger")
    return render_template("products/form.html", product=p, suppliers=suppliers)

@bp.post("/<int:product_id>/delete")
@login_required
def delete(product_id):
    p = db.session.get(Product, product_id)

    if p is None:
        abort(404)
    if p.sale_items: flash("Products with sales history cannot be deleted. You can edit the product instead.", "warning")
    else: db.session.delete(p); db.session.commit(); flash("Product deleted.", "success")
    return redirect(url_for("products.index"))
