from decimal import Decimal

from sqlalchemy.orm import Session

from core.config import settings
from core.security import get_password_hash
from database import Base, engine, SessionLocal
from models.hostel import Hostel
from models.order import Order
from models.order_item import OrderItem
from models.product import Product
from models.user import SellerStatus, User, UserRole
from models.wallet import Wallet


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def seed() -> None:
    db: Session = SessionLocal()
    try:
        if db.query(User).filter(User.email == "admin@campusly.test").first():
            return

        admin = User(
            name="Campusly Admin",
            phone="+256700000001",
            email="admin@campusly.test",
            password_hash=get_password_hash("adminpass"),
            role=UserRole.admin,
        )
        buyer = User(
            name="Test Buyer",
            phone="+256700000002",
            email="buyer@campusly.test",
            password_hash=get_password_hash("buyerpass"),
            role=UserRole.buyer,
        )
        seller_one = User(
            name="Fresh Foods Seller",
            phone="+256700000003",
            email="seller1@campusly.test",
            password_hash=get_password_hash("sellerpass"),
            role=UserRole.seller,
            seller_status=SellerStatus.approved,
            shop_name="Campus Fresh",
            campus="Makerere",
            student_id="S1001",
        )
        seller_two = User(
            name="Stationery Seller",
            phone="+256700000004",
            email="seller2@campusly.test",
            password_hash=get_password_hash("sellerpass"),
            role=UserRole.seller,
            seller_status=SellerStatus.approved,
            shop_name="Book Nook",
            campus="Kyambogo",
            student_id="S1002",
        )

        for user in [admin, buyer, seller_one, seller_two]:
            db.add(user)
            db.flush()
            db.add(Wallet(user_id=user.id, balance=Decimal("100000.00") if user.role != UserRole.admin else Decimal("0.00")))

        product_one = Product(
            seller_id=seller_one.id,
            title="Fresh Avocado Pack",
            description="A bundle of ripe avocadoes from the campus garden.",
            category="Food",
            price=Decimal("12000.00"),
            quantity=10,
        )
        product_two = Product(
            seller_id=seller_two.id,
            title="Notebook Set",
            description="Set of 5 university notebooks.",
            category="Stationery",
            price=Decimal("15000.00"),
            quantity=20,
        )
        db.add_all([product_one, product_two])

        hostels = [
            Hostel(
                name="Unity Hostel",
                location="Kampala Road",
                distance_km=Decimal("1.2"),
                rent_per_semester=Decimal("500000.00"),
                description="Secure hostel near lectures.",
                amenities=["electricity", "water", "security"],
                surveyed=True,
                listed=True,
            ),
            Hostel(
                name="Palm Gardens",
                location="Makerere Hill",
                distance_km=Decimal("0.8"),
                rent_per_semester=Decimal("420000.00"),
                description="Quiet campus boarding with meal options.",
                amenities=["wifi", "laundry"],
                surveyed=True,
                listed=True,
            ),
            Hostel(
                name="Horizon Suites",
                location="Kyebando",
                distance_km=Decimal("2.5"),
                rent_per_semester=Decimal("620000.00"),
                description="Modern rooms with a study lounge.",
                amenities=["parking", "common room", "security"],
                surveyed=True,
                listed=True,
            ),
        ]
        db.add_all(hostels)

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
    seed()
    print("Seed data created.")
