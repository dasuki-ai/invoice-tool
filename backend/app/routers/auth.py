from datetime import timedelta
import json
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from ..database import get_db
from ..auth import authenticate_user, create_access_token, get_current_user
from ..schemas import Token, LoginRequest, UserResponse, UserSettingsUpdate, UserSettings, MonthlyItem
from ..config import get_settings
from ..models import User

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


def parse_monthly_items(user: User) -> list[MonthlyItem]:
    """Parse monthly items from JSON string"""
    try:
        items = json.loads(user.monthly_items or "[]")
        return [MonthlyItem(**item) for item in items]
    except:
        return []


def user_to_response(user: User) -> dict:
    """Convert user to response with parsed monthly items"""
    return {
        "id": user.id,
        "username": user.username,
        "created_at": user.created_at,
        "business_name": user.business_name,
        "business_address": user.business_address,
        "business_id": user.business_id,
        "bank_account": user.bank_account,
        "vat_liable": user.vat_liable or False,
        "vat_percentage": user.vat_percentage or 25.5,
        "client_name": user.client_name,
        "client_address": user.client_address,
        "client_business_id": user.client_business_id,
        "hourly_rate": user.hourly_rate or 0.0,
        "monthly_items": parse_monthly_items(user)
    }


@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """Login and get access token"""
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/login/json", response_model=Token)
async def login_json(
    login_request: LoginRequest,
    db: Session = Depends(get_db)
):
    """Login with JSON body and get access token"""
    user = authenticate_user(db, login_request.username, login_request.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """Get current user info"""
    return user_to_response(current_user)


@router.put("/me/settings", response_model=UserResponse)
async def update_user_settings(
    settings_update: UserSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update current user's business settings"""
    update_data = settings_update.model_dump(exclude_unset=True)
    
    # Handle monthly_items specially - convert to JSON string
    if "monthly_items" in update_data:
        monthly_items = update_data.pop("monthly_items")
        # Items come as dicts from Pydantic, just serialize them directly
        current_user.monthly_items = json.dumps([
            item if isinstance(item, dict) else item.model_dump() 
            for item in monthly_items
        ])
    
    for field, value in update_data.items():
        setattr(current_user, field, value)
    
    db.commit()
    db.refresh(current_user)
    return user_to_response(current_user)
