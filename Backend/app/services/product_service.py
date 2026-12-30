from sqlalchemy.orm import Session
from sqlalchemy import select

from models.product import Product, ProductStatus
from models.user import User
from schemas.product import ProductCreateRequest


def list_products(db: Session, category: str | None = None, q: str | None = None) -> list[Product]:
    query = select(Product).where(Product.status == ProductStatus.active)
    if category:
        query = query.where(Product.category == category)
    if q:
        search = f"%{q}%"
        query = query.where(Product.title.ilike(search) | Product.description.ilike(search))
    return db.execute(query).scalars().all()


def get_product(db: Session, product_id: str) -> Product | None:
    return db.get(Product, product_id)


def create_product(db: Session, seller: User, data: ProductCreateRequest) -> Product:
    product = Product(
        seller_id=seller.id,
        title=data.title,
        description=data.description,
        category=data.category,
        price=data.price,
        quantity=data.quantity,
        status=ProductStatus.active,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def update_product(db: Session, seller: User, product_id: str, data) -> Product:
    product = db.get(Product, product_id)
    if not product:
        raise ValueError("Product not found")
    if product.seller_id != seller.id:
        raise PermissionError("Not authorized to update this product")

    changed = False
    if getattr(data, 'title', None) is not None:
        product.title = data.title
        changed = True
    if getattr(data, 'description', None) is not None:
        product.description = data.description
        changed = True
    if getattr(data, 'category', None) is not None:
        product.category = data.category
        changed = True
    if getattr(data, 'price', None) is not None:
        product.price = data.price
        changed = True
    if getattr(data, 'quantity', None) is not None:
        product.quantity = data.quantity
        changed = True

    if changed:
        db.add(product)
        db.commit()
        db.refresh(product)
    return product


def delete_product(db: Session, seller: User, product_id: str) -> None:
    product = db.get(Product, product_id)
    if not product:
        raise ValueError("Product not found")
    if product.seller_id != seller.id:
        raise PermissionError("Not authorized to delete this product")
    db.delete(product)
    db.commit()
