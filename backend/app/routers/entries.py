from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import date, datetime, timedelta
import calendar
import json
from ..database import get_db
from ..auth import get_current_user
from ..models import User, TimeEntry, Invoice
from ..schemas import (
    TimeEntryCreate, TimeEntryUpdate, TimeEntryResponse,
    QuickTimeEntry, DailyEntrySummary, MonthSummary, MonthlyItem
)

router = APIRouter(prefix="/entries", tags=["Time Entries"])


def parse_time(time_str: str) -> tuple[int, int]:
    """Parse time string to hours and minutes"""
    time_str = time_str.strip()
    if ":" in time_str:
        parts = time_str.split(":")
        return int(parts[0]), int(parts[1]) if len(parts) > 1 else 0
    return int(time_str), 0


def calculate_duration(start: str, end: str) -> float:
    """Calculate duration in hours between two time strings"""
    start_h, start_m = parse_time(start)
    end_h, end_m = parse_time(end)
    
    start_minutes = start_h * 60 + start_m
    end_minutes = end_h * 60 + end_m
    
    if end_minutes < start_minutes:
        # Handle overnight (though unlikely for work)
        end_minutes += 24 * 60
    
    return (end_minutes - start_minutes) / 60


def get_day_name(d: date) -> str:
    """Get day name in English"""
    return calendar.day_name[d.weekday()]


def parse_monthly_items(user: User) -> list[dict]:
    """Parse monthly items from JSON string"""
    try:
        return json.loads(user.monthly_items or "[]")
    except:
        return []


@router.post("/quick", response_model=TimeEntryResponse, status_code=status.HTTP_201_CREATED)
async def quick_add_entry(
    entry: QuickTimeEntry,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Quick add a time entry with start/end times"""
    entry_date = entry.entry_date or date.today()
    duration = calculate_duration(entry.start_time, entry.end_time)
    
    if duration <= 0:
        raise HTTPException(status_code=400, detail="End time must be after start time")
    
    db_entry = TimeEntry(
        user_id=current_user.id,
        entry_date=entry_date,
        start_time=entry.start_time,
        end_time=entry.end_time,
        duration=duration,
        description=entry.description.strip()
    )
    db.add(db_entry)
    db.commit()
    db.refresh(db_entry)
    return db_entry


@router.post("/", response_model=TimeEntryResponse, status_code=status.HTTP_201_CREATED)
async def create_entry(
    entry: TimeEntryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a time entry with explicit duration"""
    db_entry = TimeEntry(
        user_id=current_user.id,
        entry_date=entry.entry_date,
        start_time=entry.start_time,
        end_time=entry.end_time,
        duration=entry.duration,
        description=entry.description.strip()
    )
    db.add(db_entry)
    db.commit()
    db.refresh(db_entry)
    return db_entry


@router.get("/", response_model=List[TimeEntryResponse])
async def list_entries(
    month: Optional[str] = None,  # YYYY-MM format
    uninvoiced_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List time entries, optionally filtered by month"""
    query = db.query(TimeEntry).filter(TimeEntry.user_id == current_user.id)
    
    if month:
        year, month_num = map(int, month.split("-"))
        start_date = date(year, month_num, 1)
        if month_num == 12:
            end_date = date(year + 1, 1, 1)
        else:
            end_date = date(year, month_num + 1, 1)
        query = query.filter(TimeEntry.entry_date >= start_date, TimeEntry.entry_date < end_date)
    
    if uninvoiced_only:
        query = query.filter(TimeEntry.invoice_id == None)
    
    return query.order_by(TimeEntry.entry_date.desc(), TimeEntry.created_at.desc()).all()


@router.get("/today", response_model=List[TimeEntryResponse])
async def get_today_entries(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all entries for today"""
    today = date.today()
    entries = db.query(TimeEntry).filter(
        TimeEntry.user_id == current_user.id,
        TimeEntry.entry_date == today
    ).order_by(TimeEntry.created_at.desc()).all()
    return entries


@router.get("/month/{month}", response_model=MonthSummary)
async def get_month_summary(
    month: str,  # YYYY-MM format
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get summary of a month's entries grouped by day"""
    year, month_num = map(int, month.split("-"))
    start_date = date(year, month_num, 1)
    if month_num == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month_num + 1, 1)
    
    # Get all entries for the month
    entries = db.query(TimeEntry).filter(
        TimeEntry.user_id == current_user.id,
        TimeEntry.entry_date >= start_date,
        TimeEntry.entry_date < end_date
    ).order_by(TimeEntry.entry_date, TimeEntry.start_time).all()
    
    # Group by day
    entries_by_date = {}
    for entry in entries:
        d = entry.entry_date
        if d not in entries_by_date:
            entries_by_date[d] = []
        entries_by_date[d].append(entry)
    
    # Build daily summaries
    daily_summaries = []
    total_hours = 0.0
    
    for d in sorted(entries_by_date.keys()):
        day_entries = entries_by_date[d]
        day_total = sum(e.duration for e in day_entries)
        total_hours += day_total
        
        daily_summaries.append(DailyEntrySummary(
            date=d,
            day_name=get_day_name(d),
            entries=day_entries,
            total_duration=day_total,
            is_invoiced=any(e.invoice_id is not None for e in day_entries)
        ))
    
    # Calculate totals
    hourly_rate = current_user.hourly_rate or 0.0
    total_amount = total_hours * hourly_rate
    
    # Get fixed monthly items
    monthly_items = parse_monthly_items(current_user)
    fixed_items_total = sum(item.get("amount", 0) for item in monthly_items)
    
    # Check for existing draft invoice
    draft_invoice = db.query(Invoice).filter(
        Invoice.user_id == current_user.id,
        Invoice.period_month == month,
        Invoice.status == "draft"
    ).first()
    
    return MonthSummary(
        month=month,
        total_hours=total_hours,
        total_amount=total_amount,
        fixed_items_total=fixed_items_total,
        grand_total=total_amount + fixed_items_total,
        days_with_entries=len(daily_summaries),
        entries_by_day=daily_summaries,
        has_draft_invoice=draft_invoice is not None,
        draft_invoice_id=draft_invoice.id if draft_invoice else None
    )


@router.get("/{entry_id}", response_model=TimeEntryResponse)
async def get_entry(
    entry_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific time entry"""
    entry = db.query(TimeEntry).filter(
        TimeEntry.id == entry_id,
        TimeEntry.user_id == current_user.id
    ).first()
    
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    return entry


@router.put("/{entry_id}", response_model=TimeEntryResponse)
async def update_entry(
    entry_id: int,
    entry_update: TimeEntryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a time entry"""
    entry = db.query(TimeEntry).filter(
        TimeEntry.id == entry_id,
        TimeEntry.user_id == current_user.id
    ).first()
    
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    if entry.invoice_id:
        raise HTTPException(status_code=400, detail="Cannot modify invoiced entry")
    
    update_data = entry_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(entry, field, value)
    
    db.commit()
    db.refresh(entry)
    return entry


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_entry(
    entry_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a time entry"""
    entry = db.query(TimeEntry).filter(
        TimeEntry.id == entry_id,
        TimeEntry.user_id == current_user.id
    ).first()
    
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    if entry.invoice_id:
        raise HTTPException(status_code=400, detail="Cannot delete invoiced entry")
    
    db.delete(entry)
    db.commit()
    return None
