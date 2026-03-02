from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base
from .routers import auth, invoices, entries

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Invoice Tool API",
    description="Simple time tracking and invoicing",
    version="2.0.0"
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api")
app.include_router(entries.router, prefix="/api")
app.include_router(invoices.router, prefix="/api")


@app.get("/")
async def root():
    return {"message": "Invoice Tool API", "docs": "/docs"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
