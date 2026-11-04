from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from ..extensions import db
from ..models import Supplier

bp=Blueprint("suppliers", __name__, url_prefix="/suppliers")

@bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    if request.method=="POST":
        name=request.form.get("name", "").strip(); email=request.form.get("email", "").strip(); phone=request.form.get("phone", "").strip()
        try: lead=int(request.form.get("lead_time_days", "3"))
        except ValueError: lead=-1
        if not name or lead<0: flash("Supplier name and a non-negative lead time are required.", "danger")
        else: db.session.add(Supplier(name=name,email=email,phone=phone,lead_time_days=lead)); db.session.commit(); flash("Supplier added.", "success")
        return redirect(url_for("suppliers.index"))
    return render_template("suppliers/index.html", suppliers=Supplier.query.order_by(Supplier.name).all())

@bp.post("/<int:supplier_id>/delete")
@login_required
def delete(supplier_id):
    s=Supplier.query.get_or_404(supplier_id)
    if s.products: flash("This supplier is linked to products. Reassign those products before deleting.", "warning")
    else: db.session.delete(s); db.session.commit(); flash("Supplier deleted.", "success")
    return redirect(url_for("suppliers.index"))
