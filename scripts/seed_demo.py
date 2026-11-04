from decimal import Decimal
from dotenv import load_dotenv
load_dotenv()
from app import create_app
from app.extensions import db
from app.models import User, Supplier, Product, InventoryTransaction
app=create_app()
with app.app_context():
    db.create_all()
    if User.query.filter_by(email="demo@stockpilot.local").first():
        print("Demo account already exists; no changes made.")
    else:
        user=User(name="Demo Manager",email="demo@stockpilot.local"); user.set_password("DemoStockPilot!23")
        supplier=Supplier(name="Metro Wholesale",email="orders@example.test",phone="+91 90000 00000",lead_time_days=4)
        db.session.add_all([user,supplier]); db.session.flush()
        samples=[("RICE-001","Premium Rice","Grains",Decimal("42.00"),Decimal("58.00"),100,20),("SUGAR-01","White Sugar","Grocery",Decimal("35.00"),Decimal("45.00"),14,15),("OIL-001","Sunflower Oil 1L","Oil",Decimal("105.00"),Decimal("135.00"),36,10),("BISC-01","Butter Biscuits","Snacks",Decimal("8.00"),Decimal("12.00"),7,12),("TEA-001","Assam Tea 250g","Beverages",Decimal("75.00"),Decimal("99.00"),42,12)]
        for sku,name,cat,cost,price,qty,level in samples:
            p=Product(sku=sku,name=name,category=cat,cost_price=cost,selling_price=price,quantity=qty,reorder_level=level,supplier=supplier)
            db.session.add(p); db.session.flush()
            db.session.add(InventoryTransaction(product=p,transaction_type="OPENING",quantity_change=qty,note="Seeded demo opening stock",user_id=user.id))
        db.session.commit(); print("Demo data created. Login: demo@stockpilot.local / DemoStockPilot!23")
