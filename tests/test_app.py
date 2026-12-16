import pytest
from decimal import Decimal

from app.extensions import db
from app.models import User, Product, Supplier, InventoryTransaction, Sale

from app.services.inventory import (
    change_stock,
    create_sale,
    InventoryError,
    reorder_advice,
)

from app.services.analytics import (
    daily_sales,
    dashboard_metrics,
    top_products,
)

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

def test_stock_change_increases_quantity_and_records_transaction(app):
    with app.app_context():
        user = User.query.first()

        product = Product(
            sku="P5",
            name="Stock Increase Test",
            quantity=2,
            cost_price=Decimal("10"),
            selling_price=Decimal("15"),
        )

        db.session.add(product)
        db.session.commit()

        change_stock(product, 3, user.id, "RESTOCK", "New stock received")
        db.session.flush()

        assert product.quantity == 5

        transaction = InventoryTransaction.query.filter_by(
            product_id=product.id
        ).one()

        assert transaction.quantity_change == 3
        assert transaction.transaction_type == "RESTOCK"


def test_stock_change_rejects_zero_delta(app):
    with app.app_context():
        user = User.query.first()

        product = Product(
            sku="P6",
            name="Zero Change Test",
            quantity=5,
            cost_price=Decimal("10"),
            selling_price=Decimal("15"),
        )

        db.session.add(product)
        db.session.commit()

        with pytest.raises(InventoryError, match="non-zero whole number"):
            change_stock(product, 0, user.id, "ADJUSTMENT")

        assert product.quantity == 5


def test_stock_change_rejects_fractional_delta(app):
    with app.app_context():
        user = User.query.first()

        product = Product(
            sku="P7",
            name="Fractional Change Test",
            quantity=5,
            cost_price=Decimal("10"),
            selling_price=Decimal("15"),
        )

        db.session.add(product)
        db.session.commit()

        with pytest.raises(InventoryError, match="non-zero whole number"):
            change_stock(product, 1.5, user.id, "ADJUSTMENT")

        assert product.quantity == 5

def test_sale_rejects_empty_lines(app):
    with app.app_context():
        user = User.query.first()

        with pytest.raises(InventoryError, match="at least one product"):
            create_sale([], user.id)

        assert Sale.query.count() == 0


@pytest.mark.parametrize("quantity", [0, -2])
def test_sale_rejects_invalid_quantities(app, quantity):
    with app.app_context():
        user = User.query.first()

        product = Product(
            sku=f"INVALID-{quantity}",
            name="Invalid Sale Test",
            quantity=10,
            cost_price=Decimal("10"),
            selling_price=Decimal("15"),
        )

        db.session.add(product)
        db.session.commit()

        with pytest.raises(InventoryError, match="positive whole numbers"):
            create_sale([(product.id, quantity)], user.id)

        assert product.quantity == 10
        assert Sale.query.count() == 0


def test_sale_rejects_nonexistent_product(app):
    with app.app_context():
        user = User.query.first()

        with pytest.raises(InventoryError, match="no longer exists"):
            create_sale([(999999, 1)], user.id)

        assert Sale.query.count() == 0

def test_multi_product_sale_calculates_total_and_deducts_stock(app):
    with app.app_context():
        user = User.query.first()

        product_a = Product(
            sku="MULTI-A",
            name="Product A",
            quantity=10,
            cost_price=Decimal("10"),
            selling_price=Decimal("20"),
        )

        product_b = Product(
            sku="MULTI-B",
            name="Product B",
            quantity=8,
            cost_price=Decimal("5"),
            selling_price=Decimal("15"),
        )

        db.session.add_all([product_a, product_b])
        db.session.commit()

        sale = create_sale([
            (product_a.id, 2),
            (product_b.id, 3),
        ], user.id)

        assert sale.total == Decimal("85.00")
        assert product_a.quantity == 8
        assert product_b.quantity == 5
        assert len(sale.items) == 2


def test_multi_product_sale_rolls_back_all_changes(app):
    with app.app_context():
        user = User.query.first()

        product_a = Product(
            sku="ROLLBACK-A",
            name="Available Product",
            quantity=10,
            cost_price=Decimal("10"),
            selling_price=Decimal("20"),
        )

        product_b = Product(
            sku="ROLLBACK-B",
            name="Insufficient Product",
            quantity=1,
            cost_price=Decimal("5"),
            selling_price=Decimal("15"),
        )

        db.session.add_all([product_a, product_b])
        db.session.commit()

        with pytest.raises(InventoryError, match="Insufficient stock"):
            create_sale([
                (product_a.id, 2),
                (product_b.id, 3),
            ], user.id)

        assert db.session.get(Product, product_a.id).quantity == 10
        assert db.session.get(Product, product_b.id).quantity == 1
        assert Sale.query.count() == 0

def test_dashboard_metrics_calculations(app):
    with app.app_context():
        product_a = Product(
            sku="ANALYTICS-A",
            name="Analytics A",
            quantity=10,
            reorder_level=5,
            cost_price=Decimal("20"),
            selling_price=Decimal("30"),
        )

        product_b = Product(
            sku="ANALYTICS-B",
            name="Analytics B",
            quantity=3,
            reorder_level=5,
            cost_price=Decimal("10"),
            selling_price=Decimal("15"),
        )

        db.session.add_all([product_a, product_b])
        db.session.commit()

        result = dashboard_metrics()

        assert result["product_count"] == 2
        assert result["units_in_stock"] == 13
        assert result["low_stock_count"] == 1
        assert result["inventory_value"] == Decimal("230.00")
        assert result["sales_count"] == 0
        assert result["revenue"] == 0


def test_top_products_returns_empty_when_no_sales(app):
    with app.app_context():
        result = top_products()

        assert result == []


def test_top_products_respects_limit_and_ranking(app):
    with app.app_context():
        user = User.query.first()

        product_a = Product(
            sku="TOP-A",
            name="Top Product A",
            quantity=20,
            cost_price=Decimal("5"),
            selling_price=Decimal("10"),
        )

        product_b = Product(
            sku="TOP-B",
            name="Top Product B",
            quantity=20,
            cost_price=Decimal("5"),
            selling_price=Decimal("20"),
        )

        db.session.add_all([product_a, product_b])
        db.session.commit()

        create_sale([(product_a.id, 2)], user.id)
        create_sale([(product_b.id, 5)], user.id)

        result = top_products(limit=1)

        assert len(result) == 1
        assert result[0].name == "Top Product B"
        assert result[0].units == 5

@pytest.mark.parametrize(
    "days, expected_length",
    [
        (1, 1),
        (0, 1),
        (7, 7),
    ],
)
def test_daily_sales_handles_different_day_ranges(app, days, expected_length):
    with app.app_context():
        result = daily_sales(days=days)

        assert len(result) == expected_length
        assert list(result.keys()) == sorted(result.keys())
        assert all(isinstance(value, float) for value in result.values())

def test_sale_persists_sale_item_and_inventory_transaction(app):
    with app.app_context():
        user = User.query.first()

        product = Product(
            sku="INTEGRATION-01",
            name="Integration Test Product",
            quantity=10,
            cost_price=Decimal("20"),
            selling_price=Decimal("30"),
        )

        db.session.add(product)
        db.session.commit()

        product_id = product.id

        sale = create_sale([(product_id, 3)], user.id)
        sale_id = sale.id

        db.session.expire_all()

        saved_product = db.session.get(Product, product_id)
        saved_sale = db.session.get(Sale, sale_id)

        assert saved_product.quantity == 7
        assert saved_sale.total == Decimal("90.00")
        assert len(saved_sale.items) == 1
        assert saved_sale.items[0].quantity == 3

        transaction = InventoryTransaction.query.filter_by(
            product_id=product_id,
            transaction_type="SALE",
        ).one()

        assert transaction.quantity_change == -3
        assert transaction.user_id == user.id

def test_product_creation_route_saves_product_and_opening_stock(client, app):
    login(client)

    response = client.post(
        "/products/new",
        data={
            "name": "Integration Tea",
            "sku": "INT-TEA-01",
            "category": "Beverages",
            "unit": "packets",
            "cost_price": "20",
            "selling_price": "30",
            "quantity": "15",
            "reorder_level": "5",
            "supplier_id": "",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        product = Product.query.filter_by(sku="INT-TEA-01").one()

        assert product.name == "Integration Tea"
        assert product.quantity == 15
        assert product.cost_price == Decimal("20")
        assert product.selling_price == Decimal("30")

        transaction = InventoryTransaction.query.filter_by(
            product_id=product.id,
            transaction_type="OPENING",
        ).one()

        assert transaction.quantity_change == 15
        assert transaction.note == "Opening stock"


def test_product_creation_rejects_duplicate_sku(client, app):
    login(client)

    with app.app_context():
        product = Product(
            sku="DUP-001",
            name="Existing Product",
            quantity=5,
            cost_price=Decimal("10"),
            selling_price=Decimal("15"),
        )
        db.session.add(product)
        db.session.commit()

    response = client.post(
        "/products/new",
        data={
            "name": "Duplicate Product",
            "sku": "DUP-001",
            "cost_price": "10",
            "selling_price": "15",
            "quantity": "5",
            "reorder_level": "2",
            "supplier_id": "",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"already in use" in response.data

    with app.app_context():
        assert Product.query.filter_by(sku="DUP-001").count() == 1

def test_product_edit_updates_details_and_records_stock_adjustment(client, app):
    login(client)

    with app.app_context():
        product = Product(
            sku="EDIT-001",
            name="Old Product",
            quantity=10,
            cost_price=Decimal("10"),
            selling_price=Decimal("15"),
        )
        db.session.add(product)
        db.session.commit()
        product_id = product.id

    response = client.post(
        f"/products/{product_id}/edit",
        data={
            "name": "Updated Product",
            "sku": "EDIT-001",
            "category": "Updated Category",
            "unit": "pieces",
            "cost_price": "12",
            "selling_price": "20",
            "quantity": "15",
            "reorder_level": "5",
            "supplier_id": "",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        updated = db.session.get(Product, product_id)

        assert updated.name == "Updated Product"
        assert updated.quantity == 15
        assert updated.selling_price == Decimal("20")

        transaction = InventoryTransaction.query.filter_by(
            product_id=product_id,
            transaction_type="ADJUSTMENT",
        ).one()

        assert transaction.quantity_change == 5


def test_product_with_sales_history_cannot_be_deleted(client, app):
    login(client)

    with app.app_context():
        user = User.query.first()

        product = Product(
            sku="DELETE-001",
            name="Product With Sales",
            quantity=10,
            cost_price=Decimal("10"),
            selling_price=Decimal("15"),
        )
        db.session.add(product)
        db.session.commit()

        product_id = product.id
        create_sale([(product_id, 2)], user.id)

    response = client.post(
        f"/products/{product_id}/delete",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"cannot be deleted" in response.data

    with app.app_context():
        assert db.session.get(Product, product_id) is not None

def test_sales_route_records_sale_and_deducts_stock(client, app):
    login(client)

    with app.app_context():
        product = Product(
            sku="ROUTE-SALE-01",
            name="Route Sale Product",
            quantity=10,
            cost_price=Decimal("20"),
            selling_price=Decimal("30"),
        )
        db.session.add(product)
        db.session.commit()
        product_id = product.id

    response = client.post(
        "/sales",
        data={
            "product_id": [str(product_id)],
            "quantity": ["3"],
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"recorded" in response.data

    with app.app_context():
        product = db.session.get(Product, product_id)

        assert product.quantity == 7

        sale = Sale.query.one()
        assert sale.total == Decimal("90.00")

        transaction = InventoryTransaction.query.filter_by(
            product_id=product_id,
            transaction_type="SALE",
        ).one()

        assert transaction.quantity_change == -3
def test_inventory_route_records_stock_in(client, app):
    login(client)

    with app.app_context():
        product = Product(
            sku="INVENTORY-ROUTE-01",
            name="Inventory Route Test",
            quantity=10,
            cost_price=Decimal("10"),
            selling_price=Decimal("15"),
        )
        db.session.add(product)
        db.session.commit()
        product_id = product.id

    response = client.post(
        "/inventory",
        data={
            "product_id": str(product_id),
            "quantity": "5",
            "mode": "in",
            "note": "Integration test restock",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Inventory updated" in response.data

    with app.app_context():
        updated_product = db.session.get(Product, product_id)

        assert updated_product.quantity == 15

        transaction = InventoryTransaction.query.filter_by(
            product_id=product_id,
            transaction_type="STOCK_IN",
        ).one()

        assert transaction.quantity_change == 5
        assert transaction.note == "Integration test restock"

def test_analytics_route_displays_product_and_recommendations(client, app):
    login(client)

    with app.app_context():
        product = Product(
            sku="ANALYTICS-ROUTE-01",
            name="Analytics Route Product",
            quantity=2,
            reorder_level=5,
            cost_price=Decimal("10"),
            selling_price=Decimal("20"),
        )

        db.session.add(product)
        db.session.commit()

    response = client.get("/analytics")

    assert response.status_code == 200
    assert b"Analytics Route Product" in response.data

def test_inventory_csv_export_contains_product_data(client, app):
    login(client)

    with app.app_context():
        product = Product(
            sku="CSV-TEST-01",
            name="CSV Export Product",
            category="Testing",
            unit="pieces",
            cost_price=Decimal("15.00"),
            selling_price=Decimal("25.00"),
            quantity=12,
            reorder_level=4,
        )
        db.session.add(product)
        db.session.commit()

    response = client.get("/reports/inventory.csv")

    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "stockpilot-inventory.csv" in response.headers["Content-Disposition"]
    assert b"SKU,Product,Category" in response.data
    assert b"CSV-TEST-01" in response.data
    assert b"CSV Export Product" in response.data
    assert b"12" in response.data

def test_products_api_returns_saved_product_as_json(client, app):
    login(client)

    with app.app_context():
        product = Product(
            sku="API-TEST-01",
            name="API Test Product",
            quantity=20,
            reorder_level=5,
            selling_price=Decimal("50.00"),
        )
        db.session.add(product)
        db.session.commit()

    response = client.get("/api/v1/products")

    assert response.status_code == 200

    data = response.get_json()

    assert "data" in data
    assert len(data["data"]) == 1
    assert data["data"][0]["sku"] == "API-TEST-01"
    assert data["data"][0]["name"] == "API Test Product"
    assert data["data"][0]["quantity"] == 20
    assert data["data"][0]["selling_price"] == "50.00"

def test_summary_api_returns_dashboard_metrics(client, app):
    login(client)

    with app.app_context():
        product = Product(
            sku="SUMMARY-01",
            name="Summary Test Product",
            quantity=10,
            reorder_level=5,
            cost_price=Decimal("20.00"),
            selling_price=Decimal("30.00"),
        )
        db.session.add(product)
        db.session.commit()

    response = client.get("/api/v1/summary")

    assert response.status_code == 200

    data = response.get_json()

    assert data["product_count"] == 1
    assert data["units_in_stock"] == 10
    assert data["low_stock_count"] == 0
    assert data["sales_count"] == 0
    assert float(data["inventory_value"]) == 200.0

def test_products_api_requires_login(client):
    response = client.get("/api/v1/products")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

def test_summary_api_requires_login(client):
    response = client.get("/api/v1/summary")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

def test_inventory_route_rejects_zero_quantity(client, app):
    login(client)

    with app.app_context():
        product = Product(
            sku="EDGE-ZERO-01",
            name="Zero Quantity Test",
            quantity=10,
            reorder_level=5,
            selling_price=Decimal("20.00"),
        )
        db.session.add(product)
        db.session.commit()
        product_id = product.id

    response = client.post(
        "/inventory",
        data={
            "product_id": str(product_id),
            "quantity": "0",
            "mode": "in",
            "note": "Zero quantity test",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        product = db.session.get(Product, product_id)
        assert product.quantity == 10
        assert InventoryTransaction.query.filter_by(
            product_id=product_id
        ).count() == 0

    assert b"Quantity must be greater than" in response.data

def test_inventory_route_handles_nonexistent_product(client, app):
    login(client)

    response = client.post(
        "/inventory",
        data={
            "product_id": "999999",
            "quantity": "5",
            "mode": "in",
            "note": "Invalid product test",
        },
    )

    assert response.status_code == 404

    with app.app_context():
        assert Product.query.count() == 0
        assert InventoryTransaction.query.count() == 0

@pytest.mark.parametrize("quantity", ["0", "-3"])
def test_sales_route_rejects_invalid_quantity(client, app, quantity):
    login(client)

    with app.app_context():
        product = Product(
            sku=f"EDGE-SALE-{quantity.replace('-', 'N')}",
            name="Invalid Sale Quantity Product",
            quantity=10,
            reorder_level=2,
            selling_price=Decimal("25.00"),
        )
        db.session.add(product)
        db.session.commit()
        product_id = product.id

    response = client.post(
        "/sales",
        data={
            "product_id": str(product_id),
            "quantity": quantity,
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        product = db.session.get(Product, product_id)
        assert product.quantity == 10

    assert b"positive whole numbers" in response.data

def test_sales_route_handles_nonexistent_product(client, app):
    login(client)

    response = client.post(
        "/sales",
        data={
            "product_id": "999999",
            "quantity": "2",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"A selected product no longer exists." in response.data

    with app.app_context():
        assert Sale.query.count() == 0
        assert InventoryTransaction.query.count() == 0

def test_duplicate_sku_does_not_modify_existing_product(client, app):
    login(client)

    with app.app_context():
        product = Product(
            sku="EDGE-DUP-01",
            name="Original Product",
            quantity=15,
            reorder_level=5,
            selling_price=Decimal("40.00"),
        )
        db.session.add(product)
        db.session.commit()
        product_id = product.id

    response = client.post(
        "/products/new",
        data={
            "sku": "EDGE-DUP-01",
            "name": "Duplicate Product",
            "category": "Testing",
            "unit": "pieces",
            "cost_price": "20",
            "selling_price": "30",
            "quantity": "5",
            "reorder_level": "2",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        assert Product.query.filter_by(sku="EDGE-DUP-01").count() == 1

        original = db.session.get(Product, product_id)
        assert original.name == "Original Product"
        assert original.quantity == 15

def test_product_creation_rejects_negative_selling_price(client, app):
    login(client)

    response = client.post(
        "/products/new",
        data={
            "sku": "EDGE-PRICE-01",
            "name": "Negative Price Product",
            "category": "Testing",
            "unit": "pieces",
            "cost_price": "10",
            "selling_price": "-50",
            "quantity": "5",
            "reorder_level": "2",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        assert Product.query.filter_by(sku="EDGE-PRICE-01").count() == 0

def test_product_creation_rejects_empty_name(client, app):
    login(client)

    response = client.post(
        "/products/new",
        data={
            "sku": "EDGE-NAME-01",
            "name": "",
            "category": "Testing",
            "unit": "pieces",
            "cost_price": "10",
            "selling_price": "20",
            "quantity": "5",
            "reorder_level": "2",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        assert Product.query.filter_by(sku="EDGE-NAME-01").count() == 0

def test_product_creation_rejects_empty_sku(client, app):
    login(client)

    response = client.post(
        "/products/new",
        data={
            "sku": "",
            "name": "Product Without SKU",
            "category": "Testing",
            "unit": "pieces",
            "cost_price": "10",
            "selling_price": "20",
            "quantity": "5",
            "reorder_level": "2",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        assert Product.query.filter_by(
            name="Product Without SKU"
        ).count() == 0

def test_product_creation_rejects_non_numeric_quantity(client, app):
    login(client)

    response = client.post(
        "/products/new",
        data={
            "sku": "EDGE-TEXT-01",
            "name": "Invalid Quantity Product",
            "category": "Testing",
            "unit": "pieces",
            "cost_price": "10",
            "selling_price": "20",
            "quantity": "abc",
            "reorder_level": "2",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        assert Product.query.filter_by(sku="EDGE-TEXT-01").count() == 0

def test_product_creation_rejects_negative_opening_stock(client, app):
    login(client)

    response = client.post(
        "/products/new",
        data={
            "sku": "EDGE-OPEN-NEG-01",
            "name": "Negative Opening Stock",
            "category": "Testing",
            "unit": "pieces",
            "cost_price": "10",
            "selling_price": "20",
            "quantity": "-5",
            "reorder_level": "2",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        assert Product.query.filter_by(
            sku="EDGE-OPEN-NEG-01"
        ).count() == 0
def test_product_creation_rejects_negative_reorder_level(client, app):
    login(client)

    response = client.post(
        "/products/new",
        data={
            "sku": "EDGE-REORDER-01",
            "name": "Negative Reorder Level Product",
            "category": "Testing",
            "unit": "pieces",
            "cost_price": "10",
            "selling_price": "20",
            "quantity": "10",
            "reorder_level": "-3",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        assert Product.query.filter_by(
            sku="EDGE-REORDER-01"
        ).count() == 0

def test_inventory_route_handles_non_numeric_product_id(client, app):
    login(client)

    response = client.post(
        "/inventory",
        data={
            "product_id": "abc",
            "quantity": "5",
            "mode": "in",
            "note": "Invalid ID format test",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Please select a valid product." in response.data

    with app.app_context():
        assert InventoryTransaction.query.count() == 0
def test_inventory_route_handles_non_numeric_quantity(client, app):
    login(client)

    with app.app_context():
        product = Product(
            sku="QA-QTY-001",
            name="QA Quantity Test",
            category="Testing",
            cost_price=10,
            selling_price=15,
            quantity=20,
            reorder_level=5,
        )
        db.session.add(product)
        db.session.commit()
        product_id = product.id

    response = client.post(
        "/inventory",
        data={
            "product_id": str(product_id),
            "quantity": "abc",
            "mode": "in",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Quantity must be a valid whole number." in response.data

    with app.app_context():
        product = db.session.get(Product, product_id)# ---------------- SUPPLIER ROUTE TESTS ----------------

def test_supplier_creation_route_saves_supplier(client, app):
    login(client)

    response = client.post(
        "/suppliers/",
        data={
            "name": "ABC Suppliers",
            "email": "abc@example.com",
            "phone": "9876543210",
            "lead_time_days": "5",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        supplier = Supplier.query.filter_by(name="ABC Suppliers").first()
        assert supplier is not None
        assert supplier.email == "abc@example.com"
        assert supplier.lead_time_days == 5


def test_supplier_creation_rejects_empty_name(client, app):
    login(client)

    client.post(
        "/suppliers/",
        data={
            "name": "",
            "email": "abc@example.com",
            "phone": "9876543210",
            "lead_time_days": "5",
        },
        follow_redirects=True,
    )

    with app.app_context():
        assert Supplier.query.count() == 0


def test_supplier_creation_rejects_negative_lead_time(client, app):
    login(client)

    client.post(
        "/suppliers/",
        data={
            "name": "Invalid Supplier",
            "lead_time_days": "-2",
        },
        follow_redirects=True,
    )

    with app.app_context():
        assert Supplier.query.count() == 0


def test_supplier_creation_rejects_invalid_lead_time(client, app):
    login(client)

    client.post(
        "/suppliers/",
        data={
            "name": "Invalid Supplier",
            "lead_time_days": "abc",
        },
        follow_redirects=True,
    )

    with app.app_context():
        assert Supplier.query.count() == 0


def test_supplier_without_products_can_be_deleted(client, app):
    login(client)

    with app.app_context():
        supplier = Supplier(name="Delete Supplier", lead_time_days=3)
        db.session.add(supplier)
        db.session.commit()
        supplier_id = supplier.id

    response = client.post(
        f"/suppliers/{supplier_id}/delete",
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        assert db.session.get(Supplier, supplier_id) is None


def test_supplier_creation_rejects_invalid_email(client, app):
    login(client)

    client.post(
        "/suppliers/",
        data={
            "name": "Invalid Email Supplier",
            "email": "abc123@",
            "phone": "9876543210",
            "lead_time_days": "3",
        },
        follow_redirects=True,
    )

    with app.app_context():
        assert Supplier.query.count() == 0


def test_supplier_creation_rejects_invalid_phone(client, app):
    login(client)

    client.post(
        "/suppliers/",
        data={
            "name": "Invalid Phone Supplier",
            "email": "qa.supplier@example.com",
            "phone": "abc123",
            "lead_time_days": "3",
        },
        follow_redirects=True,
    )

    with app.app_context():
        assert Supplier.query.count() == 0



def test_supplier_with_products_cannot_be_deleted(client, app):
    login(client)

    with app.app_context():
        supplier = Supplier(name="Linked Supplier", lead_time_days=3)

        product = Product(
            sku="SUP-LINK-001",
            name="Linked Product",
            quantity=10,
            supplier=supplier,
            cost_price=Decimal("10"),
            selling_price=Decimal("15"),
        )

        db.session.add(product)
        db.session.commit()
        supplier_id = supplier.id

    response = client.post(
        f"/suppliers/{supplier_id}/delete",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"linked to products" in response.data

    with app.app_context():
        assert db.session.get(Supplier, supplier_id) is not None


def test_nonexistent_supplier_delete_returns_404(client):
    login(client)

    response = client.post("/suppliers/99999/delete")

    assert response.status_code == 404


# ---------------- PRODUCT 404 TESTS ----------------

def test_nonexistent_product_edit_returns_404(client):
    login(client)

    response = client.get("/products/99999/edit")

    assert response.status_code == 404


def test_nonexistent_product_delete_returns_404(client):
    login(client)

    response = client.post("/products/99999/delete")

    assert response.status_code == 404


def test_registration_rejects_duplicate_email(client):
    response = client.post(
        "/register",
        data={
            "name": "Another User",
            "email": "TEST@example.com",
            "password": "Password123!"
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"already exists" in response.data


def test_registration_successfully_creates_account(client, app):
    response = client.post(
        "/register",
        data={
            "name": "New User",
            "email": "new@example.com",
            "password": "Password123!"
        },
        follow_redirects=True,
    )

    assert response.status_code == 200

    with app.app_context():
        user = User.query.filter_by(email="new@example.com").first()
        assert user is not None
        assert user.name == "New User"


def test_login_rejects_invalid_credentials(client):
    response = client.post(
        "/login",
        data={
            "email": "test@example.com",
            "password": "WrongPassword"
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Email or password is incorrect." in response.data


def test_login_uses_safe_next_redirect(client):
    response = client.post(
        "/login?next=/products/",
        data={
            "email": "test@example.com",
            "password": "Password123!"
        },
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/products/")

def test_product_edit_rejects_duplicate_sku(client, app):
    login(client)

    with app.app_context():
        product1 = Product(
            sku="EDIT-101",
            name="First Product",
            quantity=5,
            cost_price=Decimal("10"),
            selling_price=Decimal("15"),
        )

        product2 = Product(
            sku="EDIT-102",
            name="Second Product",
            quantity=5,
            cost_price=Decimal("20"),
            selling_price=Decimal("25"),
        )

        db.session.add_all([product1, product2])
        db.session.commit()

        product_id = product1.id

    response = client.post(
        f"/products/{product_id}/edit",
        data={
            "name": "First Product",
            "sku": "EDIT-102",
            "category": "General",
            "unit": "pieces",
            "cost_price": "10",
            "selling_price": "15",
            "quantity": "5",
            "reorder_level": "2",
            "supplier_id": "",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"already in use" in response.data

    with app.app_context():
        product = db.session.get(Product, product_id)
        assert product.sku == "EDIT-101"


def test_product_without_sales_history_can_be_deleted(client, app):
    login(client)

    with app.app_context():
        product = Product(
            sku="DELETE-002",
            name="Product Without Sales",
            quantity=10,
            cost_price=Decimal("10"),
            selling_price=Decimal("15"),
        )

        db.session.add(product)
        db.session.commit()

        product_id = product.id

    response = client.post(
        f"/products/{product_id}/delete",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Product deleted." in response.data

    with app.app_context():
        assert db.session.get(Product, product_id) is None


def test_supplier_creation_handles_database_commit_failure(client, app, monkeypatch):
    login(client)

    def mock_commit():
        raise Exception("Database commit failed")

    monkeypatch.setattr(db.session, "commit", mock_commit)

    response = client.post(
        "/suppliers/",
        data={
            "name": "Failed Supplier",
            "email": "failed@example.com",
            "phone": "9876543210",
            "lead_time_days": "3",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Unable to add supplier. Please try again." in response.data

    with app.app_context():
        assert Supplier.query.filter_by(name="Failed Supplier").first() is None


def test_supplier_deletion_handles_database_commit_failure(client, app, monkeypatch):
    login(client)

    with app.app_context():
        supplier = Supplier(
            name="Supplier Delete Failure",
            lead_time_days=3,
        )
        db.session.add(supplier)
        db.session.commit()
        supplier_id = supplier.id

    def mock_commit():
        raise Exception("Database commit failed")

    monkeypatch.setattr(db.session, "commit", mock_commit)

    response = client.post(
        f"/suppliers/{supplier_id}/delete",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Unable to delete supplier. Please try again." in response.data

    with app.app_context():
        assert db.session.get(Supplier, supplier_id) is not None
