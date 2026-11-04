from flask import Blueprint, render_template, jsonify
from flask_login import login_required
from ..models import Product, Sale, InventoryTransaction
from ..services.analytics import dashboard_metrics, top_products, daily_sales

bp = Blueprint("main", __name__)

@bp.get("/")
def home(): return render_template("landing.html")

@bp.get("/dashboard")
@login_required
def dashboard():
    metrics = dashboard_metrics()
    low_stock = Product.query.filter(Product.quantity <= Product.reorder_level).order_by(Product.quantity.asc()).limit(6).all()
    recent_sales = Sale.query.order_by(Sale.sold_at.desc()).limit(6).all()
    activity = InventoryTransaction.query.order_by(InventoryTransaction.created_at.desc()).limit(6).all()
    top = top_products()
    daily = daily_sales()
    return render_template("dashboard.html", metrics=metrics, low_stock=low_stock, recent_sales=recent_sales, activity=activity, top=top, daily=daily)

@bp.get("/health")
def health(): return jsonify(status="ok", service="StockPilot"), 200
