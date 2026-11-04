
from decimal import Decimal

from app.extensions import db
from app.models import User, Product, Supplier

from app.services.inventory import (
    change_stock,
    create_sale,
    InventoryError,
    reorder_advice,
)

from app.services.analytics import daily_sales


def login(client):
    return client.post(
        "/login",
        data={
            "email": "test@example.com",
            "password": "Password123!"
        },
        follow_redirects=True,
    )


def test_health_is_public(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "ok"


def test_dashboard_requires_login(client):
    assert client.get("/dashboard").status_code in (302, 401)


def test_login_and_dashboard(client):
    response = login(client)

    assert response.status_code == 200
    assert b"Overview" in response.data


def test_registration_rejects_short_password(client):
    response = client.post(
        "/register",
        data={
            "name": "New",
            "email": "new@example.com",
            "password": "123"
        },
        follow_redirects=True,
    )

    assert b"at least 8 characters" in response.data


def test_stock_change_prevents_negative(app):
    with app.app_context():

        user = User.query.first()

        product = Product(
            sku="P1",
            name="Test",
            quantity=2,
            cost_price=Decimal("1"),
            selling_price=Decimal("2"),
        )

        db.session.add(product)
        db.session.commit()

        try:
            change_stock(product, -3, user.id, "ADJUSTMENT")

        except InventoryError:
            pass

        else:
            assert False, "Expected InventoryError"

        assert product.quantity == 2


def test_sale_deducts_stock(app):
    with app.app_context():

        user = User.query.first()

        product = Product(
            sku="P2",
            name="Test",
            quantity=5,
            cost_price=Decimal("1"),
            selling_price=Decimal("2"),
        )

        db.session.add(product)
        db.session.commit()

        sale = create_sale([(product.id, 2)], user.id)

        assert sale.total == Decimal("4.00")
        assert product.quantity == 3


def test_sale_rolls_back_on_insufficient_stock(app):
    with app.app_context():

        user = User.query.first()

        product = Product(
            sku="P3",
            name="Test",
            quantity=1,
            cost_price=Decimal("1"),
            selling_price=Decimal("2"),
        )

        db.session.add(product)
        db.session.commit()

        try:
            create_sale([(product.id, 2)], user.id)

        except InventoryError:
            pass

        else:
            assert False, "Expected InventoryError"

        assert db.session.get(Product, product.id).quantity == 1


def test_reorder_explains_calculation(app):
    with app.app_context():

        supplier = Supplier(
            name="Supplier",
            lead_time_days=4,
        )

        product = Product(
            sku="P4",
            name="Tea",
            quantity=5,
            reorder_level=10,
            supplier=supplier,
            cost_price=Decimal("1"),
            selling_price=Decimal("2"),
        )

        db.session.add(product)
        db.session.commit()

        result = reorder_advice(product, 2.0, 3)

        assert result["reorder_point"] == 14
        assert result["needs_reorder"] is True
        assert "Reorder point" in result["explanation"]


def test_daily_sales_returns_seven_days(app):
    with app.app_context():

        result = daily_sales(days=7)

        assert len(result) == 7

        # Every date should have a revenue value,
        # including dates without recorded sales.
        assert all(isinstance(value, float) for value in result.values())

        assert list(result.keys()) == sorted(result.keys())
