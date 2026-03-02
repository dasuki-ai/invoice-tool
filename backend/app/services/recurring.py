"""
Recurring invoice service.
This module handles automatic monthly invoice finalization and creation.
Can be called via a cron job or scheduled task on the 1st of each month.
"""

from datetime import date, timedelta
from sqlalchemy.orm import Session
from ..models import Company, Invoice
from ..database import SessionLocal


def get_previous_month() -> str:
    """Get the previous month in YYYY-MM format"""
    today = date.today()
    first_of_month = today.replace(day=1)
    last_month = first_of_month - timedelta(days=1)
    return last_month.strftime("%Y-%m")


def get_current_month() -> str:
    """Get the current month in YYYY-MM format"""
    return date.today().strftime("%Y-%m")


def generate_invoice_number(db: Session, company_id: int) -> str:
    """Generate sequential invoice number for a company"""
    count = db.query(Invoice).filter(Invoice.company_id == company_id).count()
    return f"INV-{company_id:04d}-{count + 1:04d}"


def process_monthly_recurring_invoices(db: Session = None):
    """
    Process all recurring invoices at the start of a new month:
    1. Finalize all draft recurring invoices from the previous month
    2. Create new draft invoices for the current month
    
    This should be called on the 1st of each month (e.g., via cron job).
    """
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True
    
    try:
        previous_month = get_previous_month()
        current_month = get_current_month()
        
        # Get all companies with recurring invoices enabled
        companies = db.query(Company).filter(
            Company.has_recurring_invoice == True
        ).all()
        
        for company in companies:
            # Find previous month's draft invoice
            prev_invoice = db.query(Invoice).filter(
                Invoice.company_id == company.id,
                Invoice.is_recurring == True,
                Invoice.recurring_month == previous_month,
                Invoice.status == "draft"
            ).first()
            
            # Finalize previous month's invoice if it exists
            if prev_invoice:
                prev_invoice.status = "finalized"
                db.commit()
            
            # Check if current month's invoice already exists
            current_invoice = db.query(Invoice).filter(
                Invoice.company_id == company.id,
                Invoice.is_recurring == True,
                Invoice.recurring_month == current_month
            ).first()
            
            # Create new invoice for current month if it doesn't exist
            if not current_invoice:
                invoice_number = generate_invoice_number(db, company.id)
                new_invoice = Invoice(
                    company_id=company.id,
                    invoice_number=invoice_number,
                    invoice_date=date.today(),
                    notes=company.default_note,
                    status="draft",
                    total=0.0,
                    is_recurring=True,
                    recurring_month=current_month
                )
                db.add(new_invoice)
                db.commit()
        
        return True
    except Exception as e:
        db.rollback()
        raise e
    finally:
        if close_db:
            db.close()


def ensure_current_month_invoices(db: Session):
    """
    Ensure all companies with recurring invoices have a current month invoice.
    Called when accessing the dashboard to ensure invoices exist.
    """
    current_month = get_current_month()
    
    companies = db.query(Company).filter(
        Company.has_recurring_invoice == True
    ).all()
    
    for company in companies:
        # Check if current month's invoice exists
        existing = db.query(Invoice).filter(
            Invoice.company_id == company.id,
            Invoice.is_recurring == True,
            Invoice.recurring_month == current_month
        ).first()
        
        if not existing:
            invoice_number = generate_invoice_number(db, company.id)
            new_invoice = Invoice(
                company_id=company.id,
                invoice_number=invoice_number,
                invoice_date=date.today(),
                notes=company.default_note,
                status="draft",
                total=0.0,
                is_recurring=True,
                recurring_month=current_month
            )
            db.add(new_invoice)
    
    db.commit()


# CLI entry point for cron job
if __name__ == "__main__":
    print("Processing monthly recurring invoices...")
    process_monthly_recurring_invoices()
    print("Done!")
