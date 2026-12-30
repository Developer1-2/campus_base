from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
load_dotenv()


from core.config import settings
from routers import auth, wallet, products, hostels, orders, admin
from database import engine
from models.base import Base

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Campus Base Backend", version="0.1.0", description="Backend for Campus Base")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

upload_path = Path(settings.upload_directory)
upload_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(upload_path)), name="uploads")

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(wallet.router, prefix="/api/wallet", tags=["wallet"])
app.include_router(products.router, prefix="/api/products", tags=["products"])
app.include_router(hostels.router, prefix="/api/hostels", tags=["hostels"])
app.include_router(orders.router, prefix="/api/orders", tags=["orders"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])


#serve uploads
uploads_path = os.path.join(os.path.dirname(__file__), "..", "uploads")
os.makedirs(uploads_path, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=uploads_path), name="uploads")

#Serve the frontend
frontend_path = os.path.join(os.path.dirname(__file__), "..", "..", "Frontend")
@app.get("/")
def home():
    return FileResponse(os.path.join(frontend_path, "landing-page.html"))

app.mount("/", StaticFiles(directory=frontend_path, html=True), name="Frontend")
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="localhost", port=8000)
