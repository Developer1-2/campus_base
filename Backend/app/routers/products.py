from fastapi import APIRouter, Depends, HTTPException, Query, status, File, Form, UploadFile
from pathlib import Path
from sqlalchemy.orm import Session

from core.dependencies import get_current_user, get_db, require_role
from core.config import settings
from core.upload_validation import save_uploaded_file, validate_uploaded_file
from schemas.product import ProductCreateRequest, ProductResponse, SellerInfo, ProductUpdateRequest
from services.product_service import create_product, get_product, list_products, update_product, delete_product

router = APIRouter()

UPLOAD_FOLDER = Path(settings.upload_directory)
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)


@router.get("", response_model=list[ProductResponse])
def list_active_products(
    category: str | None = Query(None),
    q: str | None = Query(None),
    db: Session = Depends(get_db),
):
    products = list_products(db, category, q)
    return [
        ProductResponse(
            id=product.id,
            title=product.title,
            description=product.description,
            category=product.category,
            price=float(product.price),
            quantity=product.quantity,
            image_url=product.image_url,
            status=product.status.value if hasattr(product.status, "value") else product.status,
            seller=SellerInfo(id=product.seller.id, name=product.seller.name, shop_name=product.seller.shop_name),
        )
        for product in products
    ]


@router.get("/{product_id}", response_model=ProductResponse)
def retrieve_product(product_id: str, db: Session = Depends(get_db)):
    product = get_product(db, product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return ProductResponse(
        id=product.id,
        title=product.title,
        description=product.description,
        category=product.category,
        price=float(product.price),
        quantity=product.quantity,
        image_url=product.image_url,
        status=product.status.value if hasattr(product.status, "value") else product.status,
        seller=SellerInfo(id=product.seller.id, name=product.seller.name, shop_name=product.seller.shop_name),
    )


@router.post("", response_model=ProductResponse)
def create_product_endpoint(
    payload: ProductCreateRequest,
    db: Session = Depends(get_db),
    user=Depends(require_role("seller")),
):
    if user.seller_status != "approved":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Seller must be approved to create products")
    product = create_product(db, user, payload)
    return ProductResponse(
        id=product.id,
        title=product.title,
        description=product.description,
        category=product.category,
        price=float(product.price),
        quantity=product.quantity,
        image_url=product.image_url,
        status=product.status.value if hasattr(product.status, "value") else product.status,
        seller=SellerInfo(id=product.seller.id, name=product.seller.name, shop_name=product.seller.shop_name),
    )


@router.post("/with-image", response_model=ProductResponse)
async def create_product_with_image(
    title: str = Form(...),
    description: str | None = Form(None),
    category: str = Form(...),
    price: float = Form(...),
    quantity: int = Form(...),
    image: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    user=Depends(require_role("seller")),
):
    """Create a product with optional image upload via multipart form data."""
    if user.seller_status != "approved":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Seller must be approved to create products")
    
    # Validate price and quantity
    if price <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Price must be greater than 0")
    if quantity <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quantity must be greater than 0")
    
    # Handle image upload
    image_url = None
    if image and image.filename:
        try:
            contents = await image.read()
            validate_uploaded_file(image.filename, contents, "image")
            image_url = save_uploaded_file(UPLOAD_FOLDER, image.filename, contents, "product")
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Image upload failed: {str(e)}")
    
    # Create product with image URL
    payload = ProductCreateRequest(
        title=title,
        description=description,
        category=category,
        price=price,
        quantity=quantity,
    )
    
    from models.product import Product, ProductStatus
    product = Product(
        seller_id=user.id,
        title=payload.title,
        description=payload.description,
        category=payload.category,
        price=payload.price,
        quantity=payload.quantity,
        image_url=image_url,
        status=ProductStatus.active,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    
    return ProductResponse(
        id=product.id,
        title=product.title,
        description=product.description,
        category=product.category,
        price=float(product.price),
        quantity=product.quantity,
        image_url=product.image_url,
        status=product.status.value if hasattr(product.status, "value") else product.status,
        seller=SellerInfo(id=product.seller.id, name=product.seller.name, shop_name=product.seller.shop_name),
    )


@router.patch("/{product_id}", response_model=ProductResponse)
def update_product_endpoint(product_id: str, payload: ProductUpdateRequest, db: Session = Depends(get_db), user=Depends(require_role("seller"))):
    try:
        product = update_product(db, user, product_id, payload)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    except PermissionError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to update this product")

    return ProductResponse(
        id=product.id,
        title=product.title,
        description=product.description,
        category=product.category,
        price=float(product.price),
        quantity=product.quantity,
        image_url=product.image_url,
        status=product.status.value if hasattr(product.status, "value") else product.status,
        seller=SellerInfo(id=product.seller.id, name=product.seller.name, shop_name=product.seller.shop_name),
    )


@router.delete("/{product_id}")
def delete_product_endpoint(product_id: str, db: Session = Depends(get_db), user=Depends(require_role("seller"))):
    try:
        delete_product(db, user, product_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    except PermissionError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this product")
    return {"message": "Product deleted"}
