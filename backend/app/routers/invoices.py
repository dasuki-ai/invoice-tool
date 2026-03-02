from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from datetime import date, timedelta
import json
from ..database import get_db
from ..auth import get_current_user
from ..models import User, Invoice, InvoiceItem, TimeEntry
from ..schemas import (
    InvoiceCreate, InvoiceUpdate, InvoiceResponse, InvoiceListResponse
)
from ..services.pdf_generator import generate_invoice_pdf

router = APIRouter(prefix="/invoices", tags=["Invoices"])


def generate_invoice_number(db: Session, user_id: int) -> str:
    """Generate sequential invoice number"""
    count = db.query(Invoice).filter(Invoice.user_id == user_id).count()
    return f"INV-{count + 1:04d}"


def parse_monthly_items(user: User) -> list[dict]:
    """Parse monthly items from JSON string"""
    try:
        return json.loads(user.monthly_items or "[]")
    except:
        return []


def recalculate_invoice_total(db: Session, invoice: Invoice, user: User):
    """Recalculate invoice total from time entries and fixed items"""
    hourly_rate = user.hourly_rate or 0.0
    
    # Calculate time entries total
    total_hours = sum(entry.duration for entry in invoice.time_entries)
    time_total = total_hours * hourly_rate
    
    # Calculate fixed items total
    fixed_total = sum(item.amount for item in invoice.items)
    
    invoice.total = time_total + fixed_total
    db.commit()


@router.get("/", response_model=List[InvoiceListResponse])
async def list_invoices(
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all invoices"""
    query = db.query(Invoice).filter(Invoice.user_id == current_user.id)
    
    if status_filter:
        query = query.filter(Invoice.status == status_filter)
    
    return query.order_by(Invoice.created_at.desc()).all()


@router.post("/", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
async def create_invoice(
    invoice_data: InvoiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new invoice for a month"""
    # Check if invoice already exists for this month
    existing = db.query(Invoice).filter(
        Invoice.user_id == current_user.id,
        Invoice.period_month == invoice_data.period_month
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Invoice already exists for {invoice_data.period_month}"
        )
    
    # Parse month
    year, month = map(int, invoice_data.period_month.split("-"))
    
    # Invoice date is first of the month (or today if creating for current month)
    today = date.today()
    if year == today.year and month == today.month:
        invoice_date = today
    else:
        invoice_date = date(year, month, 1)
    
    # Due date is 14 days after invoice date
    due_date = invoice_date + timedelta(days=14)
    
    # Generate invoice number
    invoice_number = generate_invoice_number(db, current_user.id)
    
    # Create invoice
    db_invoice = Invoice(
        user_id=current_user.id,
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        due_date=due_date,
        period_month=invoice_data.period_month,
        language=invoice_data.language,
        notes=invoice_data.notes,
        status="draft",
        total=0.0
    )
    db.add(db_invoice)
    db.commit()
    db.refresh(db_invoice)
    
    # Get time entries for this month and link them
    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month + 1, 1)
    
    time_entries = db.query(TimeEntry).filter(
        TimeEntry.user_id == current_user.id,
        TimeEntry.entry_date >= start_date,
        TimeEntry.entry_date < end_date,
        TimeEntry.invoice_id == None
    ).all()
    
    for entry in time_entries:
        entry.invoice_id = db_invoice.id
    
    # Add fixed monthly items
    monthly_items = parse_monthly_items(current_user)
    for item in monthly_items:
        db_item = InvoiceItem(
            invoice_id=db_invoice.id,
            description=item.get("description", ""),
            quantity=1.0,
            unit="pcs",
            rate=item.get("amount", 0),
            amount=item.get("amount", 0)
        )
        db.add(db_item)
    
    db.commit()
    
    # Recalculate total
    db.refresh(db_invoice)
    recalculate_invoice_total(db, db_invoice, current_user)
    
    # Reload with relationships
    db_invoice = db.query(Invoice).options(
        joinedload(Invoice.items),
        joinedload(Invoice.time_entries)
    ).filter(Invoice.id == db_invoice.id).first()
    
    return db_invoice


@router.get("/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get an invoice by ID"""
    invoice = db.query(Invoice).options(
        joinedload(Invoice.items),
        joinedload(Invoice.time_entries)
    ).filter(
        Invoice.id == invoice_id,
        Invoice.user_id == current_user.id
    ).first()
    
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice


@router.put("/{invoice_id}", response_model=InvoiceResponse)
async def update_invoice(
    invoice_id: int,
    invoice_update: InvoiceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update an invoice"""
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.user_id == current_user.id
    ).first()
    
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    if invoice.status == "finalized" and invoice_update.status != "draft":
        raise HTTPException(status_code=400, detail="Cannot modify finalized invoice")
    
    update_data = invoice_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(invoice, field, value)
    
    db.commit()
    db.refresh(invoice)
    
    # Reload with relationships
    invoice = db.query(Invoice).options(
        joinedload(Invoice.items),
        joinedload(Invoice.time_entries)
    ).filter(Invoice.id == invoice_id).first()
    
    return invoice


@router.delete("/{invoice_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete an invoice"""
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.user_id == current_user.id
    ).first()
    
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    if invoice.status == "finalized":
        raise HTTPException(status_code=400, detail="Cannot delete finalized invoice")
    
    # Unlink time entries
    for entry in invoice.time_entries:
        entry.invoice_id = None
    
    db.delete(invoice)
    db.commit()
    return None


@router.post("/{invoice_id}/finalize", response_model=InvoiceResponse)
async def finalize_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Finalize an invoice"""
    invoice = db.query(Invoice).filter(
        Invoice.id == invoice_id,
        Invoice.user_id == current_user.id
    ).first()
    
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    if invoice.status == "finalized":
        raise HTTPException(status_code=400, detail="Invoice is already finalized")
    
    # Recalculate total before finalizing
    recalculate_invoice_total(db, invoice, current_user)
    
    invoice.status = "finalized"
    db.commit()
    
    # Reload with relationships
    invoice = db.query(Invoice).options(
        joinedload(Invoice.items),
        joinedload(Invoice.time_entries)
    ).filter(Invoice.id == invoice_id).first()
    
    return invoice


@router.get("/{invoice_id}/pdf")
async def download_invoice_pdf(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generate and download invoice as PDF"""
    invoice = db.query(Invoice).options(
        joinedload(Invoice.items),
        joinedload(Invoice.time_entries)
    ).filter(
        Invoice.id == invoice_id,
        Invoice.user_id == current_user.id
    ).first()
    
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    pdf_bytes = generate_invoice_pdf(invoice, current_user)
    
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={invoice.invoice_number}.pdf"
        }
    )
