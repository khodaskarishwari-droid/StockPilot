from datetime import datetime, timezone
from decimal import Decimal
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from .extensions import db


def utcnow():
    return datetime.now(timezone.utc)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    def set_password(self, password): self.password_hash = generate_password_hash(password)
    def check_password(self, password): return check_password_hash(self.password_hash, password)

class Supplier(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160))
    phone = db.Column(db.String(40))
    lead_time_days = db.Column(db.Integer, nullable=False, default=3)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    products = db.relationship("Product", back_populates="supplier")

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(40), unique=True, nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False, index=True)
    category = db.Column(db.String(80), nullable=False, default="General")
    unit = db.Column(db.String(24), nullable=False, default="units")
    cost_price = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    selling_price = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    quantity = db.Column(db.Integer, nullable=False, default=0)
    reorder_level = db.Column(db.Integer, nullable=False, default=5)
    supplier_id = db.Column(db.Integer, db.ForeignKey("supplier.id"))
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    supplier = db.relationship("Supplier", back_populates="products")
    sale_items = db.relationship("SaleItem", back_populates="product")
    inventory_transactions = db.relationship("InventoryTransaction", back_populates="product", cascade="all, delete-orphan")
    __table_args__ = (db.CheckConstraint("quantity >= 0", name="ck_product_quantity_nonnegative"), db.CheckConstraint("reorder_level >= 0", name="ck_product_reorder_nonnegative"))

class Sale(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(30), unique=True, nullable=False, index=True)
    sold_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    total = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    items = db.relationship("SaleItem", back_populates="sale", cascade="all, delete-orphan")

class SaleItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey("sale.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(12, 2), nullable=False)
    line_total = db.Column(db.Numeric(12, 2), nullable=False)
    sale = db.relationship("Sale", back_populates="items")
    product = db.relationship("Product", back_populates="sale_items")
    __table_args__ = (db.CheckConstraint("quantity > 0", name="ck_sale_item_quantity_positive"),)

class InventoryTransaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False, index=True)
    transaction_type = db.Column(db.String(24), nullable=False)
    quantity_change = db.Column(db.Integer, nullable=False)
    note = db.Column(db.String(240))
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    product = db.relationship("Product", back_populates="inventory_transactions")
