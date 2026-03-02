from pydantic import BaseModel
from datetime import datetime, date
from typing import Optional


# Auth schemas
class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None


class LoginRequest(BaseModel):
    username: str
    password: str


# Monthly item schema
class MonthlyItem(BaseModel):
    description: str
    amount: float


# User/Settings schemas
class UserSettings(BaseModel):
    business_name: Optional[str] = None
    business_address: Optional[str] = None
    business_id: Optional[str] = None
    bank_account: Optional[str] = None
    vat_liable: bool = False
    vat_percentage: float = 25.5
    client_name: Optional[str] = None
    client_address: Optional[str] = None
    client_business_id: Optional[str] = None
    hourly_rate: float = 0.0
    monthly_items: list[MonthlyItem] = []


class UserSettingsUpdate(BaseModel):
    business_name: Optional[str] = None
    business_address: Optional[str] = None
    business_id: Optional[str] = None
    bank_account: Optional[str] = None
    vat_liable: Optional[bool] = None
    vat_percentage: Optional[float] = None
    client_name: Optional[str] = None
    client_address: Optional[str] = None
    client_business_id: Optional[str] = None
    hourly_rate: Optional[float] = None
    monthly_items: Optional[list[MonthlyItem]] = None


class UserResponse(BaseModel):
    id: int
    username: str
    created_at: datetime
    business_name: Optional[str] = None
    business_address: Optional[str] = None
    business_id: Optional[str] = None
    bank_account: Optional[str] = None
    vat_liable: bool = False
    vat_percentage: float = 25.5
    client_name: Optional[str] = None
    client_address: Optional[str] = None
    client_business_id: Optional[str] = None
    hourly_rate: float = 0.0
    monthly_items: list[MonthlyItem] = []

    class Config:
        from_attributes = True


# Time Entry schemas
class TimeEntryCreate(BaseModel):
    entry_date: date
    start_time: Optional[str] = None  # HH:MM
    end_time: Optional[str] = None    # HH:MM
    duration: float  # Hours
    description: str


class TimeEntryUpdate(BaseModel):
    entry_date: Optional[date] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    duration: Optional[float] = None
    description: Optional[str] = None


class TimeEntryResponse(BaseModel):
    id: int
    user_id: int
    entry_date: date
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    duration: float
    description: str
    invoice_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


# Quick add - simplified entry
class QuickTimeEntry(BaseModel):
    start_time: str  # HH:MM or just HH
    end_time: str    # HH:MM or just HH
    description: str
    entry_date: Optional[date] = None  # Defaults to today


# Daily summary
class DailyEntrySummary(BaseModel):
    date: date
    day_name: str
    entries: list[TimeEntryResponse]
    total_duration: float
    is_invoiced: bool


# Invoice Item schemas
class InvoiceItemResponse(BaseModel):
    id: int
    invoice_id: int
    description: str
    quantity: float
    unit: str
    rate: float
    amount: float

    class Config:
        from_attributes = True


# Invoice schemas
class InvoiceCreate(BaseModel):
    period_month: str  # YYYY-MM
    invoice_date: Optional[date] = None
    language: str = "fi"
    notes: Optional[str] = None


class InvoiceUpdate(BaseModel):
    invoice_date: Optional[date] = None
    due_date: Optional[date] = None
    language: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None


class InvoiceResponse(BaseModel):
    id: int
    user_id: int
    invoice_number: str
    invoice_date: date
    due_date: Optional[date] = None
    period_month: str
    language: str
    status: str
    total: float
    notes: Optional[str] = None
    created_at: datetime
    items: list[InvoiceItemResponse] = []
    time_entries: list[TimeEntryResponse] = []

    class Config:
        from_attributes = True


class InvoiceListResponse(BaseModel):
    id: int
    invoice_number: str
    invoice_date: date
    due_date: Optional[date] = None
    period_month: str
    status: str
    total: float
    created_at: datetime

    class Config:
        from_attributes = True


# Current month summary
class MonthSummary(BaseModel):
    month: str  # YYYY-MM
    total_hours: float
    total_amount: float
    fixed_items_total: float
    grand_total: float
    days_with_entries: int
    entries_by_day: list[DailyEntrySummary]
    has_draft_invoice: bool
    draft_invoice_id: Optional[int] = None
