from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Date, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Business settings
    business_name = Column(String(200))
    business_address = Column(Text)
    business_id = Column(String(50))  # Y-tunnus
    bank_account = Column(String(50))  # IBAN
    vat_liable = Column(Boolean, default=False)
    vat_percentage = Column(Float, default=25.5)
    
    # Client settings (single client)
    client_name = Column(String(200))
    client_address = Column(Text)
    client_business_id = Column(String(50))  # Client Y-tunnus
    
    # Default rates
    hourly_rate = Column(Float, default=0.0)
    
    # Fixed monthly items (JSON array of {description, amount})
    monthly_items = Column(Text, default="[]")  # JSON string

    invoices = relationship("Invoice", back_populates="user", cascade="all, delete-orphan")
    time_entries = relationship("TimeEntry", back_populates="user", cascade="all, delete-orphan")


class TimeEntry(Base):
    """Individual time entry - can add multiple per day"""
    __tablename__ = "time_entries"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    entry_date = Column(Date, nullable=False)
    start_time = Column(String(5))  # HH:MM format (optional, for reference)
    end_time = Column(String(5))    # HH:MM format (optional, for reference)
    duration = Column(Float, nullable=False)  # Duration in hours
    description = Column(String(500), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Link to invoice (null until invoiced)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=True)

    user = relationship("User", back_populates="time_entries")
    invoice = relationship("Invoice", back_populates="time_entries")


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    invoice_number = Column(String(50), nullable=False)
    invoice_date = Column(Date, nullable=False)
    due_date = Column(Date)
    period_month = Column(String(7), nullable=False)  # YYYY-MM format
    language = Column(String(10), default="fi")
    status = Column(String(20), default="draft")  # draft, finalized
    total = Column(Float, default=0.0)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="invoices")
    time_entries = relationship("TimeEntry", back_populates="invoice")
    items = relationship("InvoiceItem", back_populates="invoice", cascade="all, delete-orphan")


class InvoiceItem(Base):
    """Fixed items on invoice (like monthly subscriptions)"""
    __tablename__ = "invoice_items"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    description = Column(String(500), nullable=False)
    quantity = Column(Float, nullable=False, default=1.0)
    unit = Column(String(20), default="pcs")
    rate = Column(Float, nullable=False)
    amount = Column(Float, nullable=False)

    invoice = relationship("Invoice", back_populates="items")
