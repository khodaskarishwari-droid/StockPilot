
import re

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort,
)
from flask_login import login_required

from ..extensions import db
from ..models import Supplier


bp = Blueprint("suppliers", __name__, url_prefix="/suppliers")


EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
)

PHONE_PATTERN = re.compile(
    r"^(?:\+91)?[6-9]\d{9}$"
)


@bp.route("/", methods=["GET", "POST"])
@login_required
def index():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        lead_time = request.form.get("lead_time_days", "3").strip()

        # Validate supplier name
        if not name:
            flash("Supplier name is required.", "danger")
            return redirect(url_for("suppliers.index"))

        # Validate lead time
        try:
            lead = int(lead_time)
        except (ValueError, TypeError):
            flash("Please enter a valid lead time.", "danger")
            return redirect(url_for("suppliers.index"))

        if lead < 0:
            flash("Lead time must be a non-negative number.", "danger")
            return redirect(url_for("suppliers.index"))

        # Validate email when provided
        if email and not EMAIL_PATTERN.fullmatch(email):
            flash("Please enter a valid email address.", "danger")
            return redirect(url_for("suppliers.index"))

        # Validate phone when provided
        if phone and not PHONE_PATTERN.fullmatch(phone):
            flash(
                "Please enter a valid Indian phone number "
                "(10 digits or +91 followed by 10 digits).",
                "danger",
            )
            return redirect(url_for("suppliers.index"))

        # Create supplier only after all validations pass
        supplier = Supplier(
            name=name,
            email=email or None,
            phone=phone or None,
            lead_time_days=lead,
        )

        try:
            db.session.add(supplier)
            db.session.commit()
            flash("Supplier added successfully.", "success")

        except Exception:
            db.session.rollback()
            flash("Unable to add supplier. Please try again.", "danger")

        return redirect(url_for("suppliers.index"))

    suppliers = Supplier.query.order_by(Supplier.name).all()

    return render_template(
        "suppliers/index.html",
        suppliers=suppliers,
    )


@bp.post("/<int:supplier_id>/delete")
@login_required
def delete(supplier_id):

    supplier = db.session.get(Supplier, supplier_id)

    if supplier is None:
        abort(404)

    if supplier.products:
        flash(
            "This supplier is linked to products. "
            "Reassign those products before deleting.",
            "warning",
        )
    else:
        try:
            db.session.delete(supplier)
            db.session.commit()
            flash("Supplier deleted successfully.", "success")

        except Exception:
            db.session.rollback()
            flash("Unable to delete supplier. Please try again.", "danger")

    return redirect(url_for("suppliers.index"))
