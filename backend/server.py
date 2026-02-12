from fastapi import FastAPI, APIRouter, HTTPException, Depends, UploadFile, File, Form, Request, status, Response, Cookie
from fastapi.responses import FileResponse, StreamingResponse, JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import base64
import io
from PIL import Image
import PyPDF2
import json
import jwt
from passlib.context import CryptContext
import random
import razorpay
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent
import asyncio
import httpx
import pyotp
import qrcode
from io import BytesIO
import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT & Password hashing
JWT_SECRET = os.environ.get('JWT_SECRET', 'change_me_in_production')
JWT_ALGORITHM = 'HS256'
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Razorpay client
razorpay_key_id = os.environ.get('RAZORPAY_KEY_ID', '')
razorpay_key_secret = os.environ.get('RAZORPAY_KEY_SECRET', '')
razorpay_client = razorpay.Client(auth=(razorpay_key_id, razorpay_key_secret)) if razorpay_key_id else None

# Create uploads directory
UPLOADS_DIR = ROOT_DIR / 'uploads'
UPLOADS_DIR.mkdir(exist_ok=True)

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ==================== MODELS ====================

class UserBase(BaseModel):
    username: str
    email: EmailStr
    name: str
    picture: Optional[str] = None
    language_preference: str = "en"
    business_name: Optional[str] = None
    business_gstin: Optional[str] = None
    business_address: Optional[str] = None
    business_phone: Optional[str] = None
    business_logo: Optional[str] = None

class UserResponse(BaseModel):
    user_id: str
    username: str
    email: str
    name: str
    picture: Optional[str] = None
    language_preference: str
    business_name: Optional[str] = None
    business_gstin: Optional[str] = None
    business_logo: Optional[str] = None
    subscription_plan: str = "free"
    email_verified: bool = False
    created_at: str

class UserProfileUpdate(BaseModel):
    name: Optional[str] = None
    language_preference: Optional[str] = None
    business_name: Optional[str] = None
    business_gstin: Optional[str] = None
    business_address: Optional[str] = None
    business_phone: Optional[str] = None
    whatsapp_expense_number: Optional[str] = None
    business_logo: Optional[str] = None

# New Auth Models
class SignupRequest(BaseModel):
    username: str
    email: EmailStr
    password: str
    name: str
    plan_level: Optional[int] = 0  # Default to Standard plan

class VerifyEmailRequest(BaseModel):
    email: EmailStr
    token: str

class LoginRequest(BaseModel):
    username: str
    password: str

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordWithTokenRequest(BaseModel):
    token: str
    new_password: str

class BillExtractedData(BaseModel):
    seller_gstin: Optional[str] = None
    seller_name: Optional[str] = None
    buyer_gstin: Optional[str] = None
    buyer_name: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    products: List[Dict[str, Any]] = []
    subtotal: Optional[float] = None
    cgst: Optional[float] = None
    sgst: Optional[float] = None
    igst: Optional[float] = None
    total_gst: Optional[float] = None
    total_amount: Optional[float] = None
    confidence_score: float = 0.0

class BillResponse(BaseModel):
    id: str
    user_id: str
    file_name: str
    file_type: str
    upload_date: str
    ocr_status: str
    extracted_data: Optional[BillExtractedData] = None

class CustomerBase(BaseModel):
    name: str
    gstin: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None

class CustomerResponse(CustomerBase):
    id: str
    user_id: str
    total_purchases: float = 0.0
    created_at: str

class ProductBase(BaseModel):
    name: str
    hsn_code: Optional[str] = None
    unit: str = "pcs"
    default_price: float = 0.0
    available_quantity: float = 0.0  # NEW: Stock quantity
    reorder_level: float = 0.0  # NEW: Minimum stock level (10% threshold)
    total_ordered: float = 0.0  # NEW: Track total quantity ordered

class ProductResponse(ProductBase):
    id: str
    user_id: str
    created_at: str
    stock_status: Optional[str] = None  # NEW: "critical", "low", "healthy"

class InvoiceItem(BaseModel):
    product_name: str
    hsn_code: Optional[str] = None
    quantity: float
    unit: str = "pcs"
    rate: float
    amount: float

class InvoiceCreate(BaseModel):
    customer_id: Optional[str] = None
    customer_name: str
    customer_email: str  # Made mandatory
    customer_gstin: Optional[str] = None
    customer_address: Optional[str] = None
    items: List[InvoiceItem]
    notes: Optional[str] = None

class InvoiceResponse(BaseModel):
    id: str
    user_id: str
    invoice_number: str
    invoice_date: str
    customer_name: str
    customer_gstin: Optional[str] = None
    items: List[InvoiceItem]
    subtotal: float
    cgst: float
    sgst: float
    igst: float
    total_gst: float
    total_amount: float
    created_at: str

class DashboardStats(BaseModel):
    total_bills: int
    total_customers: int
    total_sales: float
    total_gst: float
    monthly_sales: float
    monthly_gst: float
    recent_bills: List[BillResponse]

# ==================== IVR PAYMENT REMINDER MODELS ====================

class PaymentReminderConfig(BaseModel):
    """Configuration for automated payment reminders"""
    omc_id: str
    calls_per_day: int  # 1, 3, or 5
    start_date: str  # ISO format date
    end_date: Optional[str] = None  # Optional end date
    enabled: bool = True

class PaymentReminderResponse(BaseModel):
    """Payment reminder configuration response"""
    id: str
    user_id: str
    omc_id: str
    po_number: str
    pending_amount: float
    due_date: str
    calls_per_day: int
    start_date: str
    end_date: Optional[str] = None
    enabled: bool
    created_at: str
    
class ReminderCallLog(BaseModel):
    """Log entry for reminder call attempts"""
    id: str
    reminder_id: str
    omc_id: str
    call_timestamp: str
    status: str  # 'scheduled', 'completed', 'failed', 'no_answer'
    duration: Optional[int] = None  # Call duration in seconds
    notes: Optional[str] = None

# ==================== END IVR MODELS ====================

class SubscriptionOrder(BaseModel):
    plan: str
    billing_cycle: str = "monthly"

# ==================== AUTHENTICATION HELPERS ====================

def generate_otp() -> str:
    """Generate 6-digit OTP"""
    return str(random.randint(100000, 999999))

def generate_token() -> str:
    """Generate secure random token"""
    return str(uuid.uuid4())

def hash_password(password: str) -> str:
    """Hash password using bcrypt"""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    return pwd_context.verify(plain_password, hashed_password)

async def send_email(to_email: str, subject: str, html_content: str):
    """Send email using SMTP"""
    try:
        smtp_host = os.environ.get('SMTP_HOST', 'smtp.gmail.com')
        smtp_port = int(os.environ.get('SMTP_PORT', '587'))
        smtp_user = os.environ.get('SMTP_USER')
        smtp_password = os.environ.get('SMTP_PASSWORD')
        smtp_from = os.environ.get('SMTP_FROM', smtp_user)
        
        if not smtp_user or not smtp_password:
            logger.error("SMTP credentials not configured")
            return False
        
        # Create message
        message = MIMEMultipart('alternative')
        message['Subject'] = subject
        message['From'] = smtp_from
        message['To'] = to_email
        
        # Attach HTML content
        html_part = MIMEText(html_content, 'html')
        message.attach(html_part)
        
        # Send email
        await aiosmtplib.send(
            message,
            hostname=smtp_host,
            port=smtp_port,
            username=smtp_user,
            password=smtp_password,
            start_tls=True,
        )
        
        logger.info(f"Email sent successfully to {to_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {str(e)}")
        return False

async def send_verification_email(email: str, token: str):
    """Send email verification link"""
    frontend_url = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:3000').replace('/api', '')
    verify_link = f"{frontend_url}/verify-email?token={token}"
    
    subject = "Verify Your Bizupy Account"
    html_content = f"""
    <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <div style="background-color: #0d9488; padding: 20px; text-align: center;">
                <h1 style="color: white; margin: 0;">Bizupy</h1>
            </div>
            <div style="padding: 30px; background-color: #f9fafb;">
                <h2 style="color: #1f2937;">Verify Your Email Address</h2>
                <p style="color: #4b5563; font-size: 16px;">
                    Thank you for signing up with Bizupy! To complete your registration, please verify your email address by clicking the button below:
                </p>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="{verify_link}" style="background-color: #0d9488; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">
                        Verify Email Address
                    </a>
                </div>
                <p style="color: #6b7280; font-size: 14px;">
                    Or copy and paste this link in your browser:<br>
                    <a href="{verify_link}" style="color: #0d9488;">{verify_link}</a>
                </p>
                <p style="color: #6b7280; font-size: 14px; margin-top: 30px;">
                    This link will expire in 24 hours.
                </p>
                <p style="color: #6b7280; font-size: 14px;">
                    If you didn't create this account, please ignore this email.
                </p>
            </div>
            <div style="background-color: #e5e7eb; padding: 20px; text-align: center;">
                <p style="color: #6b7280; font-size: 12px; margin: 0;">
                    © 2025 Bizupy. All rights reserved.
                </p>
            </div>
        </body>
    </html>
    """
    
    return await send_email(email, subject, html_content)

async def send_password_reset_email(email: str, token: str):
    """Send password reset link"""
    frontend_url = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:3000').replace('/api', '')
    reset_link = f"{frontend_url}/reset-password?token={token}"
    
    subject = "Reset Your Bizupy Password"
    html_content = f"""
    <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <div style="background-color: #0d9488; padding: 20px; text-align: center;">
                <h1 style="color: white; margin: 0;">Bizupy</h1>
            </div>
            <div style="padding: 30px; background-color: #f9fafb;">
                <h2 style="color: #1f2937;">Reset Your Password</h2>
                <p style="color: #4b5563; font-size: 16px;">
                    We received a request to reset your password. Click the button below to create a new password:
                </p>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="{reset_link}" style="background-color: #0d9488; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">
                        Reset Password
                    </a>
                </div>
                <p style="color: #6b7280; font-size: 14px;">
                    Or copy and paste this link in your browser:<br>
                    <a href="{reset_link}" style="color: #0d9488;">{reset_link}</a>
                </p>
                <p style="color: #6b7280; font-size: 14px; margin-top: 30px;">
                    This link will expire in 1 hour.
                </p>
                <p style="color: #6b7280; font-size: 14px;">
                    If you didn't request this password reset, please ignore this email. Your password will remain unchanged.
                </p>
            </div>
            <div style="background-color: #e5e7eb; padding: 20px; text-align: center;">
                <p style="color: #6b7280; font-size: 12px; margin: 0;">
                    © 2025 Bizupy. All rights reserved.
                </p>
            </div>
        </body>
    </html>
    """
    
    return await send_email(email, subject, html_content)

async def get_current_user_from_token(token: str) -> dict:
    """Get user from session token"""
    try:
        # Find session in database
        session = await db.user_sessions.find_one({"session_token": token}, {"_id": 0})
        if not session:
            raise HTTPException(status_code=401, detail="Invalid session")
        
        # Check expiry
        expires_at = session["expires_at"]
        if isinstance(expires_at, str):
            expires_at = datetime.fromisoformat(expires_at)
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=401, detail="Session expired")
        
        # Get user
        user = await db.users.find_one({"user_id": session["user_id"]}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        return user
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error verifying session: {str(e)}")
        raise HTTPException(status_code=401, detail="Invalid session")

async def get_current_user(
    request: Request,
    session_token: Optional[str] = Cookie(None)
) -> dict:
    """Get current user from cookie or Authorization header"""
    # Try cookie first
    if session_token:
        return await get_current_user_from_token(session_token)
    
    # Try Authorization header
    auth_header = request.headers.get('Authorization')
    if auth_header and auth_header.startswith('Bearer '):
        token = auth_header.split(' ')[1]
        return await get_current_user_from_token(token)
    
    raise HTTPException(status_code=401, detail="Not authenticated")

# ==================== AUTH ENDPOINTS ====================

@api_router.post("/auth/signup")
async def signup(signup_data: SignupRequest):
    """Signup with username, email, password and plan selection"""
    try:
        # Check if username already exists
        existing_user = await db.users.find_one({"username": signup_data.username}, {"_id": 0})
        if existing_user:
            raise HTTPException(status_code=400, detail="Username already registered")
        
        # Check if email already exists
        existing_email = await db.users.find_one({"email": signup_data.email}, {"_id": 0})
        if existing_email:
            raise HTTPException(status_code=400, detail="Email already registered")
        
        # Validate password strength
        if len(signup_data.password) < 8:
            raise HTTPException(status_code=400, detail="Password must be at least 8 characters long")
        
        # Determine plan level
        is_admin = signup_data.username.lower() in ["vikesh106", "vikesh105", "vikesh104"]
        
        if is_admin:
            plan_level = PlanLevel.BUSINESS
        else:
            # Use plan from signup request (0=Standard, 1=Pro, 2=Business)
            plan_level = signup_data.plan_level if signup_data.plan_level in [0, 1, 2] else PlanLevel.STANDARD
        
        # Generate verification token
        verification_token = generate_token()
        token_expiry = datetime.now(timezone.utc) + timedelta(hours=24)
        
        # Create user
        user_id = f"user_{uuid.uuid4().hex[:12]}"
        hashed_pw = hash_password(signup_data.password)
        
        new_user = {
            "user_id": user_id,
            "username": signup_data.username,
            "email": signup_data.email,
            "name": signup_data.name,
            "password_hash": hashed_pw,
            "email_verified": is_admin,  # Superusers auto-verified
            "verification_token": verification_token if not is_admin else None,
            "verification_token_expiry": token_expiry.isoformat() if not is_admin else None,
            "language_preference": "en",
            "plan_level": plan_level,  # Set plan level at signup
            "is_superuser": is_admin,
            "bill_count": 0,
            "payment_status": "pending" if plan_level > 0 and not is_admin else "completed",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.users.insert_one(new_user)
        
        # Create subscription record
        from subscription_module import PLAN_CONFIGS
        subscription = {
            "user_id": user_id,
            "plan_level": plan_level,
            "plan_name": "Superuser (Unlimited)" if is_admin else PLAN_CONFIGS[plan_level]["name"],
            "status": "pending" if plan_level > 0 and not is_admin else "active",
            "is_superuser": is_admin,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": None if plan_level == PlanLevel.STANDARD or is_admin else (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
            "daily_uploads_used": 0,
            "last_upload_date": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.user_subscriptions.insert_one(subscription)
        
        # Send verification email (skip for superusers)
        if not is_admin:
            email_sent = await send_verification_email(signup_data.email, verification_token)
            
            if not email_sent:
                logger.warning(f"Failed to send verification email to {signup_data.email}")
        
        logger.info(f"User signup successful: {signup_data.username} (Plan: {plan_level}, Superuser: {is_admin})")
        
        # Return response with payment requirement flag
        response = {
            "message": "Signup successful. Please check your email to verify your account." if not is_admin else "Superuser account created successfully.",
            "username": signup_data.username,
            "email": signup_data.email,
            "plan_level": plan_level,
            "is_superuser": is_admin,
            "requires_payment": plan_level > 0 and not is_admin
        }
        
        # Add plan details for paid plans
        if plan_level > 0 and not is_admin:
            plan_config = PLAN_CONFIGS[plan_level]
            response["plan_details"] = {
                "name": plan_config["name"],
                "price": plan_config["price"],
                "daily_upload_limit": plan_config["daily_upload_limit"]
            }
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Signup error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Signup failed: {str(e)}")

@api_router.post("/auth/verify-email")
async def verify_email(verify_data: VerifyEmailRequest):
    """Verify email with token"""
    try:
        user = await db.users.find_one({"email": verify_data.email}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        if user.get("email_verified"):
            return {"message": "Email already verified"}
        
        # Check token
        if not user.get("verification_token") or user["verification_token"] != verify_data.token:
            raise HTTPException(status_code=400, detail="Invalid verification token")
        
        # Check token expiry
        token_expiry = datetime.fromisoformat(user["verification_token_expiry"])
        if token_expiry < datetime.now(timezone.utc):
            raise HTTPException(status_code=400, detail="Verification token expired. Please request a new one.")
        
        # Mark email as verified
        await db.users.update_one(
            {"email": verify_data.email},
            {"$set": {
                "email_verified": True,
                "verification_token": None,
                "verification_token_expiry": None
            }}
        )
        
        logger.info(f"Email verified: {verify_data.email}")
        
        return {"message": "Email verified successfully. You can now login."}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Email verification error: {str(e)}")
        raise HTTPException(status_code=500, detail="Verification failed")

@api_router.post("/auth/resend-verification")
async def resend_verification(request: dict):
    """Resend verification email"""
    try:
        email = request.get('email')
        if not email:
            raise HTTPException(status_code=400, detail="Email is required")
        
        user = await db.users.find_one({"email": email}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        if user.get("email_verified"):
            return {"message": "Email already verified"}
        
        # Generate new verification token
        verification_token = generate_token()
        token_expiry = datetime.now(timezone.utc) + timedelta(hours=24)
        
        await db.users.update_one(
            {"email": email},
            {"$set": {
                "verification_token": verification_token,
                "verification_token_expiry": token_expiry.isoformat()
            }}
        )
        
        # Send verification email
        email_sent = await send_verification_email(email, verification_token)
        
        if not email_sent:
            logger.warning(f"Failed to send verification email to {email}")
            # Return success anyway, but log the failure
        
        return {"message": "Verification email sent. Please check your inbox."}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Resend verification error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to resend verification email")

@api_router.post("/auth/manual-verify")
async def manual_verify_email(request: dict):
    """Manually verify email (temporary endpoint for testing)"""
    try:
        username = request.get('username')
        if not username:
            raise HTTPException(status_code=400, detail="Username is required")
        
        user = await db.users.find_one({"username": username}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Mark email as verified
        await db.users.update_one(
            {"username": username},
            {"$set": {"email_verified": True}}
        )
        
        logger.info(f"Email manually verified for user: {username}")
        
        return {"message": "Email verified successfully. You can now login."}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Manual verification error: {str(e)}")
        raise HTTPException(status_code=500, detail="Verification failed")

@api_router.post("/auth/login")
async def login(login_data: LoginRequest, response: Response):
    """Login with username and password"""
    try:
        user = await db.users.find_one({"username": login_data.username}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=401, detail="Invalid username or password")
        
        # Verify password
        if not verify_password(login_data.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid username or password")
        
        # Check if email is verified (skip for superusers)
        is_admin = user.get("is_superuser", False) or is_superuser(login_data.username)
        if not user.get("email_verified") and not is_admin:
            raise HTTPException(status_code=403, detail="Email not verified. Please check your email and verify your account.")
        
        # Get user's plan and features
        plan_features = await get_plan_features(db, user["user_id"], login_data.username)
        
        # Create session
        session_token = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)
        
        await db.user_sessions.delete_many({"user_id": user["user_id"]})
        
        session_doc = {
            "user_id": user["user_id"],
            "session_token": session_token,
            "expires_at": expires_at.isoformat(),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.user_sessions.insert_one(session_doc)
        
        response.set_cookie(
            key="session_token",
            value=session_token,
            httponly=True,
            secure=False,
            samesite="lax",
            path="/",
            max_age=7 * 24 * 60 * 60
        )
        
        logger.info(f"Login successful: {login_data.username} (Plan: {plan_features['plan_level']}, Superuser: {plan_features.get('is_superuser', False)})")
        
        return {
            "user": UserResponse(**user),
            "session_token": session_token,
            "message": "Login successful",
            "plan": {
                "plan_level": plan_features["plan_level"],
                "plan_name": plan_features["plan_name"],
                "is_superuser": plan_features.get("is_superuser", False),
                "features": plan_features["features"],
                "upload_limits": plan_features["upload_limits"]
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Login failed")

@api_router.post("/auth/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    """Request password reset email"""
    try:
        user = await db.users.find_one({"email": request.email}, {"_id": 0})
        if not user:
            # Don't reveal if email exists
            return {"message": "If the email exists, a password reset link has been sent"}
        
        # Generate reset token
        reset_token = generate_token()
        token_expiry = datetime.now(timezone.utc) + timedelta(hours=1)
        
        await db.users.update_one(
            {"email": request.email},
            {"$set": {
                "reset_token": reset_token,
                "reset_token_expiry": token_expiry.isoformat()
            }}
        )
        
        # Send password reset email
        email_sent = await send_password_reset_email(request.email, reset_token)
        
        if not email_sent:
            logger.warning(f"Failed to send password reset email to {request.email}")
        
        logger.info(f"Password reset requested: {request.email}")
        
        return {"message": "If the email exists, a password reset link has been sent"}
        
    except Exception as e:
        logger.error(f"Forgot password error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process request")

@api_router.post("/auth/reset-password")
async def reset_password(request: ResetPasswordWithTokenRequest):
    """Reset password with token"""
    try:
        user = await db.users.find_one({"reset_token": request.token}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=404, detail="Invalid or expired reset token")
        
        # Check token expiry
        token_expiry = datetime.fromisoformat(user["reset_token_expiry"])
        if token_expiry < datetime.now(timezone.utc):
            raise HTTPException(status_code=400, detail="Reset token expired")
        
        # Validate new password
        if len(request.new_password) < 8:
            raise HTTPException(status_code=400, detail="Password must be at least 8 characters long")
        
        # Update password
        new_hash = hash_password(request.new_password)
        await db.users.update_one(
            {"user_id": user["user_id"]},
            {"$set": {
                "password_hash": new_hash,
                "reset_token": None,
                "reset_token_expiry": None
            }}
        )
        
        # Invalidate all sessions
        await db.user_sessions.delete_many({"user_id": user["user_id"]})
        
        logger.info(f"Password reset successful: {user['email']}")
        
        return {"message": "Password reset successful. Please login with your new password."}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Reset password error: {str(e)}")
        raise HTTPException(status_code=500, detail="Password reset failed")

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(user: dict = Depends(get_current_user)):
    """Get current user info"""
    return UserResponse(**user)

@api_router.get("/auth/plan-status")
async def get_plan_status(user: dict = Depends(get_current_user)):
    """Get user's current plan and upload limits"""
    from subscription_module import check_upload_limit, get_plan_features, PLAN_CONFIGS
    
    username = user.get('username')
    user_id = user.get('user_id')
    plan_level = user.get('plan_level', 0)
    
    # Get upload limit status
    upload_status = await check_upload_limit(db, user_id, username)
    
    # Get plan features
    features = await get_plan_features(db, user_id, username)
    
    # Get plan config
    plan_config = PLAN_CONFIGS.get(plan_level, PLAN_CONFIGS[0])
    
    return {
        "plan_level": plan_level,
        "plan_name": plan_config["name"],
        "price": plan_config["price"],
        "uploads": {
            "limit": upload_status.get("limit", 0),
            "used": upload_status.get("uploads_used", 0),
            "remaining": upload_status.get("remaining", 0),
            "allowed": upload_status.get("allowed", False)
        },
        "features": features.get("features", {}),
        "is_superuser": user.get("is_superuser", False)
    }

@api_router.post("/auth/logout")
async def logout(
    response: Response,
    user: dict = Depends(get_current_user),
    session_token: Optional[str] = Cookie(None)
):
    """Logout user"""
    if session_token:
        await db.user_sessions.delete_one({"session_token": session_token})
    
    response.delete_cookie(key="session_token", path="/")
    return {"message": "Logged out successfully"}

@api_router.post("/auth/upload-logo")
async def upload_logo(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user)
):
    """Upload business logo"""
    allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp']
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type. Only JPG, PNG, and WEBP are allowed.")
    
    try:
        file_content = await file.read()
        
        # Optimize and resize image
        img = Image.open(io.BytesIO(file_content))
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Resize to max 400x400 for logo
        max_size = 400
        img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        
        # Save optimized logo
        logo_id = f"logo_{user['user_id']}"
        logo_path = UPLOADS_DIR / f"{logo_id}.jpg"
        img.save(logo_path, format='JPEG', quality=90, optimize=True)
        
        # Update user profile with logo path
        logo_url = f"/uploads/{logo_id}.jpg"
        await db.users.update_one(
            {"user_id": user['user_id']},
            {"$set": {"business_logo": logo_url}}
        )
        
        return {"message": "Logo uploaded successfully", "logo_url": logo_url}
        
    except Exception as e:
        logger.error(f"Error uploading logo: {str(e)}")
        raise HTTPException(status_code=500, detail="Error uploading logo")

@api_router.put("/auth/profile")
async def update_profile(profile: UserProfileUpdate, user: dict = Depends(get_current_user)):
    """Update user profile"""
    update_data = profile.model_dump(exclude_unset=True)
    await db.users.update_one({"user_id": user['user_id']}, {"$set": update_data})
    return {"message": "Profile updated successfully"}

# ==================== BILL PROCESSING ====================

async def extract_bill_data(image_base64: str) -> BillExtractedData:
    """Extract bill data using OpenAI GPT-5.2 vision with enhanced error handling"""
    try:
        emergent_key = os.environ.get('EMERGENT_LLM_KEY')
        if not emergent_key:
            logger.error("EMERGENT_LLM_KEY not found in environment")
            raise Exception("EMERGENT_LLM_KEY not found")
        
        chat = LlmChat(
            api_key=emergent_key,
            session_id=str(uuid.uuid4()),
            system_message="""You are an expert Indian GST bill/invoice data extractor. 

CRITICAL: Extract ALL financial values with high precision.

Required JSON structure:
{
  "seller_gstin": "string or null",
  "seller_name": "string or null",
  "buyer_gstin": "string or null",
  "buyer_name": "string or null",
  "invoice_number": "string or null",
  "invoice_date": "YYYY-MM-DD or null",
  "products": [{"name": "string", "hsn_code": "string", "quantity": number, "rate": number, "amount": number}],
  "subtotal": number or null,
  "cgst": number or null,
  "sgst": number or null,
  "igst": number or null,
  "total_gst": number or null,
  "total_amount": number or null,
  "confidence_score": number (0-1)
}

IMPORTANT:
- For financial fields (subtotal, cgst, sgst, igst, total_gst, total_amount), extract the NUMERIC value only (no currency symbols)
- If field is not visible, use null
- confidence_score should reflect OCR quality
- Return ONLY valid JSON, no markdown formatting"""
        ).with_model("openai", "gpt-5.2")
        
        image_content = ImageContent(image_base64=image_base64)
        user_message = UserMessage(
            text="Extract all GST bill/invoice information from this image. Pay special attention to all monetary amounts. Return as JSON.",
            file_contents=[image_content]
        )
        
        response = await chat.send_message(user_message)
        logger.info(f"OCR Response received, length: {len(response)}")
        
        # Parse JSON response with robust cleaning
        try:
            response_text = response.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith('```'):
                # Find the JSON content between code blocks
                lines = response_text.split('\n')
                json_lines = []
                in_json = False
                for line in lines:
                    if line.startswith('```'):
                        in_json = not in_json
                        continue
                    if in_json or (not line.startswith('```') and '{' in line):
                        json_lines.append(line)
                response_text = '\n'.join(json_lines).strip()
            
            # Additional cleaning
            if response_text.startswith('json'):
                response_text = response_text[4:].strip()
            
            logger.info(f"Cleaned response text: {response_text[:200]}...")
            
            data = json.loads(response_text)
            
            # Validate that we got at least some data
            if not data or (data.get('confidence_score', 0) == 0 and not any([
                data.get('subtotal'), data.get('total_amount'), 
                data.get('invoice_number'), data.get('seller_name')
            ])):
                logger.warning("OCR returned empty or very low confidence data")
            
            extracted = BillExtractedData(**data)
            logger.info(f"OCR Success - Confidence: {extracted.confidence_score}, Total: {extracted.total_amount}")
            return extracted
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}\nResponse: {response[:500]}")
            # Return empty data but with error indicator
            return BillExtractedData(confidence_score=0.0)
            
    except Exception as e:
        logger.error(f"Error extracting bill data: {str(e)}", exc_info=True)
        return BillExtractedData(confidence_score=0.0)

def convert_to_base64(file_content: bytes, file_type: str) -> str:
    """Convert image or PDF to base64"""
    try:
        if file_type.lower() == 'pdf':
            return base64.b64encode(file_content).decode('utf-8')
        else:
            img = Image.open(io.BytesIO(file_content))
            if img.mode != 'RGB':
                img = img.convert('RGB')
            max_size = 2048
            if max(img.size) > max_size:
                ratio = max_size / max(img.size)
                new_size = tuple(int(dim * ratio) for dim in img.size)
                img = img.resize(new_size, Image.Resampling.LANCZOS)
            buffered = io.BytesIO()
            img.save(buffered, format="JPEG", quality=85)
            return base64.b64encode(buffered.getvalue()).decode('utf-8')
    except Exception as e:
        logger.error(f"Error converting file to base64: {str(e)}")
        raise

@api_router.post("/bills/upload", response_model=BillResponse)
async def upload_bill(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user)
):
    """Upload and process bill with plan-based limits"""
    
    # Get username for superuser check
    user_doc = await db.users.find_one({"user_id": user['user_id']}, {"_id": 0, "username": 1})
    username = user_doc.get("username") if user_doc else None
    
    # Check upload limit based on plan (superusers bypass)
    upload_check = await check_upload_limit(db, user['user_id'], username)
    
    if not upload_check["allowed"]:
        if upload_check.get("reason") == "upgrade_required":
            raise HTTPException(
                status_code=403,
                detail={
                    "message": upload_check["message"],
                    "plan_level": upload_check["plan_level"],
                    "upgrade_required": True
                }
            )
        else:
            raise HTTPException(
                status_code=429,
                detail={
                    "message": f"Daily upload limit ({upload_check['limit']}) reached. You can upload again tomorrow or upgrade your plan.",
                    "limit": upload_check["limit"],
                    "used": upload_check.get("uploads_used", 0),
                    "plan_level": upload_check["plan_level"]
                }
            )
    
    allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'application/pdf']
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type. Only JPG, PNG, and PDF are allowed.")
    
    try:
        file_content = await file.read()
        file_type = 'pdf' if file.content_type == 'application/pdf' else 'image'
        
        file_id = str(uuid.uuid4())
        file_ext = file.filename.split('.')[-1] if '.' in file.filename else 'jpg'
        file_path = UPLOADS_DIR / f"{file_id}.{file_ext}"
        with open(file_path, 'wb') as f:
            f.write(file_content)
        
        image_base64 = convert_to_base64(file_content, file_type)
        extracted_data = await extract_bill_data(image_base64)
        
        # Log OCR results for debugging with detailed field info
        logger.info(f"Bill OCR completed - File: {file.filename}")
        logger.info(f"  Confidence: {extracted_data.confidence_score}")
        logger.info(f"  Subtotal: {extracted_data.subtotal}")
        logger.info(f"  CGST: {extracted_data.cgst}")
        logger.info(f"  SGST: {extracted_data.sgst}")
        logger.info(f"  IGST: {extracted_data.igst}")
        logger.info(f"  Total: {extracted_data.total_amount}")
        
        # Determine OCR status
        ocr_status = "completed" if extracted_data.confidence_score > 0.3 else "low_confidence"
        if extracted_data.confidence_score == 0:
            ocr_status = "failed"
        
        bill = {
            "id": file_id,
            "user_id": user['user_id'],
            "file_name": file.filename,
            "file_path": str(file_path),
            "file_type": file_type,
            "upload_date": datetime.now(timezone.utc).isoformat(),
            "ocr_status": ocr_status,
            "extracted_data": extracted_data.model_dump()
        }
        await db.bills.insert_one(bill)
        
        # Increment upload count for plan tracking
        await increment_upload_count(db, user['user_id'])
        
        await db.users.update_one(
            {"user_id": user['user_id']},
            {"$inc": {"bill_count": 1}}
        )
        
        if extracted_data.buyer_name:
            existing_customer = await db.customers.find_one({
                "user_id": user['user_id'],
                "name": extracted_data.buyer_name
            }, {"_id": 0})
            
            if not existing_customer:
                customer = {
                    "id": str(uuid.uuid4()),
                    "user_id": user['user_id'],
                    "name": extracted_data.buyer_name,
                    "gstin": extracted_data.buyer_gstin,
                    "total_purchases": extracted_data.total_amount or 0.0,
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
                await db.customers.insert_one(customer)
            else:
                await db.customers.update_one(
                    {"id": existing_customer['id']},
                    {"$inc": {"total_purchases": extracted_data.total_amount or 0.0}}
                )
        
        return BillResponse(**bill)
        
    except Exception as e:
        logger.error(f"Error processing bill: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing bill: {str(e)}")

@api_router.get("/bills", response_model=List[BillResponse])
async def get_bills(
    skip: int = 0,
    limit: int = 50,
    user: dict = Depends(get_current_user)
):
    """Get all bills for user"""
    bills = await db.bills.find(
        {"user_id": user['user_id']},
        {"_id": 0}
    ).sort("upload_date", -1).skip(skip).limit(limit).to_list(limit)
    return [BillResponse(**bill) for bill in bills]

@api_router.get("/bills/{bill_id}", response_model=BillResponse)
async def get_bill(bill_id: str, user: dict = Depends(get_current_user)):
    """Get single bill"""
    bill = await db.bills.find_one({"id": bill_id, "user_id": user['user_id']}, {"_id": 0})
    if not bill:
        raise HTTPException(status_code=404, detail="Bill not found")
    return BillResponse(**bill)

@api_router.put("/bills/{bill_id}")
async def update_bill(
    bill_id: str,
    extracted_data: BillExtractedData,
    user: dict = Depends(get_current_user)
):
    """Update bill extracted data"""
    result = await db.bills.update_one(
        {"id": bill_id, "user_id": user['user_id']},
        {"$set": {"extracted_data": extracted_data.model_dump()}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Bill not found")
    
    await db.audit_logs.insert_one({
        "id": str(uuid.uuid4()),
        "user_id": user['user_id'],
        "action": "update_bill",
        "entity_type": "bill",
        "entity_id": bill_id,
        "timestamp": datetime.now(timezone.utc).isoformat()
    })
    
    return {"message": "Bill updated successfully"}

@api_router.delete("/bills/{bill_id}")
async def delete_bill(bill_id: str, user: dict = Depends(get_current_user)):
    """Delete bill"""
    bill = await db.bills.find_one({"id": bill_id, "user_id": user['user_id']}, {"_id": 0})
    if not bill:
        raise HTTPException(status_code=404, detail="Bill not found")
    
    file_path = Path(bill['file_path'])
    if file_path.exists():
        file_path.unlink()
    
    await db.bills.delete_one({"id": bill_id})
    return {"message": "Bill deleted successfully"}

# ==================== LEDGER ====================

@api_router.get("/ledger")
async def get_ledger(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    customer: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get ledger entries"""
    query = {"user_id": user['user_id']}
    
    bills = await db.bills.find(query, {"_id": 0}).sort("upload_date", -1).to_list(1000)
    
    ledger_entries = []
    for bill in bills:
        data = bill.get('extracted_data', {})
        if data:
            ledger_entries.append({
                "date": bill['upload_date'],
                "customer": data.get('buyer_name', 'N/A'),
                "invoice_number": data.get('invoice_number', 'N/A'),
                "products": len(data.get('products', [])),
                "subtotal": data.get('subtotal', 0),
                "cgst": data.get('cgst', 0),
                "sgst": data.get('sgst', 0),
                "igst": data.get('igst', 0),
                "total_gst": data.get('total_gst', 0),
                "total_amount": data.get('total_amount', 0)
            })
    
    return {"entries": ledger_entries}

@api_router.get("/ledger/export")
async def export_ledger(
    format: str = "xlsx",
    user: dict = Depends(get_current_user)
):
    """Export ledger to Excel or CSV"""
    bills = await db.bills.find({"user_id": user['user_id']}, {"_id": 0}).sort("upload_date", -1).to_list(1000)
    
    if format == "xlsx":
        wb = Workbook()
        ws = wb.active
        ws.title = "Ledger"
        
        headers = ["Date", "Customer", "Invoice No", "Products", "Subtotal", "CGST", "SGST", "IGST", "Total GST", "Total Amount"]
        ws.append(headers)
        
        for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="0F766E", end_color="0F766E", fill_type="solid")
            cell.alignment = Alignment(horizontal="center")
        
        for bill in bills:
            data = bill.get('extracted_data', {})
            if data:
                ws.append([
                    bill['upload_date'][:10],
                    data.get('buyer_name', 'N/A'),
                    data.get('invoice_number', 'N/A'),
                    len(data.get('products', [])),
                    data.get('subtotal', 0),
                    data.get('cgst', 0),
                    data.get('sgst', 0),
                    data.get('igst', 0),
                    data.get('total_gst', 0),
                    data.get('total_amount', 0)
                ])
        
        excel_file = io.BytesIO()
        wb.save(excel_file)
        excel_file.seek(0)
        
        return StreamingResponse(
            excel_file,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=ledger.xlsx"}
        )
    
    return {"message": "CSV export not implemented yet"}

# ==================== LEDGER MANUAL ENTRY ====================

@api_router.post("/ledger/manual-entry")
async def add_manual_ledger_entry(
    entry_data: dict,
    user: dict = Depends(get_current_user)
):
    """Add manual ledger entry (purchase or sale)"""
    try:
        # Create a bill entry for ledger tracking
        bill_data = {
            "id": str(uuid.uuid4()),
            "user_id": user['user_id'],
            "upload_date": entry_data.get('date', datetime.now(timezone.utc).isoformat()),
            "file_path": None,  # Manual entry, no file
            "entry_type": entry_data.get('entry_type', 'purchase'),
            "manual_entry": True,
            "extracted_data": {
                "invoice_number": entry_data.get('invoice_number'),
                "invoice_date": entry_data.get('date'),
                "buyer_name": entry_data.get('party_name') if entry_data.get('entry_type') == 'sale' else user.get('name'),
                "seller_name": entry_data.get('party_name') if entry_data.get('entry_type') == 'purchase' else user.get('name'),
                "buyer_gstin": entry_data.get('gstin') if entry_data.get('entry_type') == 'sale' else user.get('gstin'),
                "seller_gstin": entry_data.get('gstin') if entry_data.get('entry_type') == 'purchase' else user.get('gstin'),
                "subtotal": entry_data.get('amount', 0),
                "cgst": entry_data.get('cgst', 0),
                "sgst": entry_data.get('sgst', 0),
                "igst": entry_data.get('igst', 0),
                "total_amount": entry_data.get('total_amount', 0),
                "description": entry_data.get('description', ''),
                "products": []
            },
            "confidence_score": 1.0,  # Manual entry is 100% confident
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.bills.insert_one(bill_data)
        
        return {
            "message": "Manual ledger entry added successfully",
            "entry_id": bill_data['id'],
            "entry_type": entry_data.get('entry_type')
        }
    except Exception as e:
        logger.error(f"Error adding manual ledger entry: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== CUSTOMERS ====================

@api_router.post("/customers", response_model=CustomerResponse)
async def create_customer(customer: CustomerBase, user: dict = Depends(get_current_user)):
    customer_data = customer.model_dump()
    customer_data.update({
        "id": str(uuid.uuid4()),
        "user_id": user['user_id'],
        "total_purchases": 0.0,
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    await db.customers.insert_one(customer_data)
    return CustomerResponse(**customer_data)

@api_router.get("/customers", response_model=List[CustomerResponse])
async def get_customers(
    omc_only: bool = True,  # Default to show only OMC customers
    user: dict = Depends(get_current_user)
):
    """
    Get customers list. 
    By default, only returns customers created from OMC invoice flow.
    Set omc_only=false to get all customers.
    """
    if omc_only:
        # Get all invoices with omc_id (invoices created from OMC flow)
        omc_invoices = await db.invoices.find(
            {
                "user_id": user['user_id'],
                "omc_id": {"$exists": True, "$ne": None}
            },
            {"customer_id": 1, "customer_name": 1, "_id": 0}
        ).to_list(1000)
        
        # Get unique customer IDs from OMC invoices
        omc_customer_ids = set()
        omc_customer_names = set()
        
        for invoice in omc_invoices:
            if invoice.get('customer_id'):
                omc_customer_ids.add(invoice['customer_id'])
            if invoice.get('customer_name'):
                omc_customer_names.add(invoice['customer_name'])
        
        if not omc_customer_ids and not omc_customer_names:
            # No OMC customers yet
            return []
        
        # Fetch customers that match OMC customer IDs or names
        customers = await db.customers.find(
            {
                "user_id": user['user_id'],
                "$or": [
                    {"id": {"$in": list(omc_customer_ids)}},
                    {"name": {"$in": list(omc_customer_names)}}
                ]
            },
            {"_id": 0}
        ).to_list(1000)
    else:
        # Get all customers
        customers = await db.customers.find({"user_id": user['user_id']}, {"_id": 0}).to_list(1000)
    
    return [CustomerResponse(**c) for c in customers]

@api_router.put("/customers/{customer_id}")
async def update_customer(
    customer_id: str,
    customer: CustomerBase,
    user: dict = Depends(get_current_user)
):
    result = await db.customers.update_one(
        {"id": customer_id, "user_id": user['user_id']},
        {"$set": customer.model_dump(exclude_unset=True)}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Customer not found")
    return {"message": "Customer updated successfully"}

@api_router.delete("/customers/{customer_id}")
async def delete_customer(customer_id: str, user: dict = Depends(get_current_user)):
    result = await db.customers.delete_one({"id": customer_id, "user_id": user['user_id']}
    )
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Customer not found")
    return {"message": "Customer deleted successfully"}

@api_router.get("/customers/search")
async def search_customers(
    q: str,
    user: dict = Depends(get_current_user)
):
    """Search customers by name"""
    customers = await db.customers.find(
        {
            "user_id": user['user_id'],
            "name": {"$regex": q, "$options": "i"}
        },
        {"_id": 0}
    ).limit(10).to_list(10)
    return [CustomerResponse(**c) for c in customers]

@api_router.get("/customers/{customer_id}/ledger")
async def get_customer_ledger(
    customer_id: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get customer ledger with running balance"""
    try:
        # Get customer
        customer = await db.customers.find_one(
            {"id": customer_id, "user_id": user['user_id']},
            {"_id": 0}
        )
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        # Build query for invoices
        invoice_query = {
            "user_id": user['user_id'],
            "$or": [
                {"customer_id": customer_id},
                {"customer_name": customer['name']}
            ]
        }
        
        # Add date filtering if provided
        if start_date or end_date:
            date_filter = {}
            if start_date:
                start = datetime.fromisoformat(start_date).replace(tzinfo=timezone.utc)
                date_filter["$gte"] = start.isoformat()
            if end_date:
                end = datetime.fromisoformat(end_date).replace(hour=23, minute=59, second=59, tzinfo=timezone.utc)
                date_filter["$lte"] = end.isoformat()
            if date_filter:
                invoice_query["invoice_date"] = date_filter
        
        # Get all invoices for this customer
        invoices = await db.invoices.find(invoice_query, {"_id": 0}).sort("invoice_date", 1).to_list(1000)
        
        # Build ledger entries with running balance
        ledger_entries = []
        running_balance = 0.0
        
        for invoice in invoices:
            invoice_date = invoice.get('invoice_date', '')[:10]
            invoice_amount = invoice.get('total_amount', 0.0)
            invoice_id = invoice.get('id')
            invoice_number = invoice.get('invoice_number', 'N/A')
            
            # Get products from invoice items
            items = invoice.get('items', [])
            products = []
            total_qty = 0
            for item in items:
                products.append(item.get('product_name', 'N/A'))
                total_qty += item.get('quantity', 0)
            
            product_str = ", ".join(products[:3])  # Show first 3 products
            if len(products) > 3:
                product_str += f" +{len(products) - 3} more"
            
            # Get PO number from OMC if available
            po_number = "N/A"
            omc_id = invoice.get('omc_id')
            if omc_id:
                omc = await db.omc_records.find_one({"id": omc_id}, {"_id": 0, "po_id": 1})
                if omc and omc.get('po_id'):
                    po = await db.purchase_orders.find_one({"id": omc['po_id']}, {"_id": 0, "po_number": 1})
                    if po:
                        po_number = po.get('po_number', 'N/A')
            
            # Add invoice entry
            running_balance += invoice_amount
            ledger_entries.append({
                "date": invoice_date,
                "type": "invoice",
                "po_number": po_number,
                "invoice_number": invoice_number,
                "products": product_str,
                "quantity": total_qty,
                "invoice_amount": invoice_amount,
                "payment_received": 0.0,
                "payment_date": "",
                "payment_method": "",
                "running_balance": running_balance
            })
            
            # Get payments for this invoice (via OMC)
            if omc_id:
                payments = await db.payment_records.find(
                    {"omc_id": omc_id},
                    {"_id": 0}
                ).sort("payment_date", 1).to_list(100)
                
                for payment in payments:
                    payment_date = payment.get('payment_date', '')[:10]
                    payment_amount = payment.get('amount', 0.0)
                    payment_method = payment.get('payment_method', 'N/A')
                    
                    # Filter payments by date range if specified
                    if start_date or end_date:
                        include_payment = True
                        if start_date and payment_date < start_date:
                            include_payment = False
                        if end_date and payment_date > end_date:
                            include_payment = False
                        if not include_payment:
                            continue
                    
                    # Add payment entry
                    running_balance -= payment_amount
                    ledger_entries.append({
                        "date": payment_date,
                        "type": "payment",
                        "po_number": po_number,
                        "invoice_number": invoice_number,
                        "products": "",
                        "quantity": 0,
                        "invoice_amount": 0.0,
                        "payment_received": payment_amount,
                        "payment_date": payment_date,
                        "payment_method": payment_method,
                        "running_balance": running_balance
                    })
        
        # Sort all entries by date
        ledger_entries.sort(key=lambda x: x['date'])
        
        # Recalculate running balance after sorting
        running_balance = 0.0
        for entry in ledger_entries:
            if entry['type'] == 'invoice':
                running_balance += entry['invoice_amount']
            else:
                running_balance -= entry['payment_received']
            entry['running_balance'] = running_balance
        
        # Calculate summary statistics
        total_business = sum(e['invoice_amount'] for e in ledger_entries if e['type'] == 'invoice')
        total_received = sum(e['payment_received'] for e in ledger_entries if e['type'] == 'payment')
        total_outstanding = total_business - total_received
        
        # Collect unique invoice and PO information for header
        invoice_info = []
        seen_invoices = set()
        for invoice in invoices:
            inv_num = invoice.get('invoice_number', 'N/A')
            if inv_num not in seen_invoices:
                seen_invoices.add(inv_num)
                
                # Get PO number
                po_num = "N/A"
                omc_id = invoice.get('omc_id')
                if omc_id:
                    omc = await db.omc_records.find_one({"id": omc_id}, {"_id": 0, "po_id": 1})
                    if omc and omc.get('po_id'):
                        po = await db.purchase_orders.find_one({"id": omc['po_id']}, {"_id": 0, "po_number": 1})
                        if po:
                            po_num = po.get('po_number', 'N/A')
                
                invoice_info.append({
                    "invoice_number": inv_num,
                    "invoice_date": invoice.get('invoice_date', '')[:10],
                    "po_number": po_num
                })
        
        return {
            "customer": customer,
            "summary": {
                "total_business": round(total_business, 2),
                "total_received": round(total_received, 2),
                "total_outstanding": round(total_outstanding, 2)
            },
            "invoice_info": invoice_info,
            "ledger": ledger_entries
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating customer ledger: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error generating ledger: {str(e)}")

@api_router.get("/customers/{customer_id}/ledger/export")
async def export_customer_ledger_pdf(
    customer_id: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Export customer ledger as PDF"""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib.enums import TA_CENTER, TA_RIGHT
        import io
        
        # Get ledger data (reuse existing logic)
        ledger_response = await get_customer_ledger(customer_id, start_date, end_date, user)
        customer = ledger_response['customer']
        summary = ledger_response['summary']
        ledger = ledger_response['ledger']
        invoice_info = ledger_response['invoice_info']
        
        # Create PDF
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
        elements = []
        styles = getSampleStyleSheet()
        
        # Title style
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        # Add title
        elements.append(Paragraph(f"Customer Ledger Report", title_style))
        elements.append(Spacer(1, 0.2*inch))
        
        # Customer details
        customer_data = [
            ["Customer Name:", customer['name']],
            ["GSTIN:", customer.get('gstin', 'N/A')],
            ["Phone:", customer.get('phone', 'N/A')]
        ]
        customer_table = Table(customer_data, colWidths=[2*inch, 4*inch])
        customer_table.setStyle(TableStyle([
            ('FONT', (0, 0), (-1, -1), 'Helvetica', 10),
            ('FONT', (0, 0), (0, -1), 'Helvetica-Bold', 10),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        elements.append(customer_table)
        elements.append(Spacer(1, 0.2*inch))
        
        # Invoice Information
        if invoice_info:
            elements.append(Paragraph("Invoice Details", styles['Heading3']))
            invoice_data = [["Invoice Number", "Invoice Date", "PO Number"]]
            for inv in invoice_info:
                invoice_data.append([
                    inv['invoice_number'],
                    inv['invoice_date'],
                    inv['po_number']
                ])
            invoice_table = Table(invoice_data, colWidths=[2*inch, 2*inch, 2*inch])
            invoice_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e0e0e0')),
                ('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 9),
                ('FONT', (0, 1), (-1, -1), 'Helvetica', 9),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.grey),
                ('BOX', (0, 0), (-1, -1), 0.5, colors.black),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            elements.append(invoice_table)
            elements.append(Spacer(1, 0.2*inch))
        
        # Summary
        summary_data = [
            ["Total Business Done", f"₹{summary['total_business']:,.2f}"],
            ["Total Received", f"₹{summary['total_received']:,.2f}"],
            ["Total Outstanding", f"₹{summary['total_outstanding']:,.2f}"]
        ]
        summary_table = Table(summary_data, colWidths=[3*inch, 3*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f0f0f0')),
            ('FONT', (0, 0), (-1, -1), 'Helvetica-Bold', 11),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('BOX', (0, 0), (-1, -1), 1, colors.black),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 0.4*inch))
        
        # Date range if applicable
        if start_date or end_date:
            date_text = f"Period: {start_date or 'All'} to {end_date or 'All'}"
            elements.append(Paragraph(date_text, styles['Normal']))
            elements.append(Spacer(1, 0.2*inch))
        
        # Ledger table
        if ledger:
            ledger_data = [["Payment Type", "Products", "Qty", "Inv Amt", "Payment", "Pay Date", "Balance"]]
            for entry in ledger:
                ledger_data.append([
                    entry.get('payment_method', '-') or '-',
                    (entry.get('products', '-') or '-')[:30],
                    str(entry.get('quantity', '-')) if entry.get('quantity', 0) > 0 else '-',
                    f"₹{entry.get('invoice_amount', 0):,.0f}" if entry.get('invoice_amount', 0) > 0 else '-',
                    f"₹{entry.get('payment_received', 0):,.0f}" if entry.get('payment_received', 0) > 0 else '-',
                    entry.get('payment_date', '-')[:10] if entry.get('payment_date') else '-',
                    f"₹{entry.get('running_balance', 0):,.0f}"
                ])
            
            ledger_table = Table(ledger_data, colWidths=[1*inch, 1.8*inch, 0.5*inch, 1*inch, 1*inch, 1*inch, 1*inch])
            ledger_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4a4a4a')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 8),
                ('FONT', (0, 1), (-1, -1), 'Helvetica', 7),
                ('ALIGN', (2, 1), (-1, -1), 'RIGHT'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.grey),
                ('BOX', (0, 0), (-1, -1), 0.5, colors.black),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9f9f9')]),
            ]))
            elements.append(ledger_table)
        else:
            elements.append(Paragraph("No transactions found for the selected period.", styles['Normal']))
        
        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        
        from fastapi.responses import StreamingResponse
        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=customer_ledger_{customer['name'].replace(' ', '_')}.pdf"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting ledger PDF: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error exporting PDF: {str(e)}")

@api_router.post("/customers/send-monthly-ledgers")
async def send_monthly_ledgers(user: dict = Depends(get_current_user)):
    """Send monthly customer ledgers to all customers with invoices in current month"""
    try:
        import smtplib
        from email.mime.multipart import MIMEMultipart
        from email.mime.text import MIMEText
        from email.mime.application import MIMEApplication
        from datetime import datetime, timezone
        from calendar import monthrange
        
        # Get current month dates
        now = datetime.now(timezone.utc)
        start_date = datetime(now.year, now.month, 1, tzinfo=timezone.utc).isoformat()
        last_day = monthrange(now.year, now.month)[1]
        end_date = datetime(now.year, now.month, last_day, 23, 59, 59, tzinfo=timezone.utc).isoformat()
        
        # Get business email from settings
        settings = await db.users.find_one({"user_id": user['user_id']}, {"_id": 0})
        business_email = settings.get('business_email') or settings.get('email', 'noreply@bizupy.com')
        business_name = settings.get('business_name', 'Bizupy')
        
        # Get all customers with invoices in current month
        invoices = await db.invoices.find({
            "user_id": user['user_id'],
            "invoice_date": {
                "$gte": start_date,
                "$lte": end_date
            }
        }, {"_id": 0}).to_list(1000)
        
        # Group by customer
        customer_ids = set(inv.get('customer_id') for inv in invoices if inv.get('customer_id'))
        
        if not customer_ids:
            raise HTTPException(status_code=404, detail="No invoices found for current month")
        
        sent_count = 0
        failed_emails = []
        
        for customer_id in customer_ids:
            try:
                # Get customer details
                customer = await db.customers.find_one(
                    {"id": customer_id, "user_id": user['user_id']},
                    {"_id": 0}
                )
                
                if not customer or not customer.get('email'):
                    failed_emails.append(f"{customer.get('name', 'Unknown')} - No email")
                    continue
                
                # Generate ledger PDF for this month
                ledger_response = await get_customer_ledger(
                    customer_id,
                    start_date[:10],
                    end_date[:10],
                    user
                )
                
                # Generate PDF
                from reportlab.lib import colors
                from reportlab.lib.pagesizes import A4
                from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
                from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
                from reportlab.lib.units import inch
                from reportlab.lib.enums import TA_CENTER
                import io
                
                customer_data = ledger_response['customer']
                summary = ledger_response['summary']
                ledger = ledger_response['ledger']
                invoice_info = ledger_response['invoice_info']
                
                buffer = io.BytesIO()
                doc = SimpleDocTemplate(buffer, pagesize=A4)
                elements = []
                styles = getSampleStyleSheet()
                
                title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=16, alignment=TA_CENTER)
                elements.append(Paragraph(f"Monthly Ledger - {customer_data['name']}", title_style))
                elements.append(Spacer(1, 0.2*inch))
                
                # Customer info
                cust_table = Table([
                    ["Customer:", customer_data['name']],
                    ["Period:", f"{start_date[:10]} to {end_date[:10]}"],
                    ["Total Business:", f"₹{summary['total_business']:,.2f}"],
                    ["Total Received:", f"₹{summary['total_received']:,.2f}"],
                    ["Outstanding:", f"₹{summary['total_outstanding']:,.2f}"]
                ], colWidths=[2*inch, 4*inch])
                cust_table.setStyle(TableStyle([
                    ('FONT', (0, 0), (0, -1), 'Helvetica-Bold', 10),
                    ('FONT', (1, 0), (1, -1), 'Helvetica', 10),
                ]))
                elements.append(cust_table)
                elements.append(Spacer(1, 0.2*inch))
                
                # Invoice info
                if invoice_info:
                    inv_data = [["Invoice #", "Date", "PO #"]]
                    for inv in invoice_info:
                        inv_data.append([inv['invoice_number'], inv['invoice_date'], inv['po_number']])
                    inv_table = Table(inv_data, colWidths=[2*inch, 2*inch, 2*inch])
                    inv_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 9),
                        ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.black),
                        ('BOX', (0, 0), (-1, -1), 0.5, colors.black),
                    ]))
                    elements.append(inv_table)
                    elements.append(Spacer(1, 0.2*inch))
                
                # Ledger table
                if ledger:
                    ledger_data = [["Type", "Products", "Qty", "Invoice", "Payment", "Date", "Balance"]]
                    for entry in ledger:
                        ledger_data.append([
                            entry.get('payment_method', '-') or '-',
                            (entry.get('products', '-') or '-')[:20],
                            str(entry.get('quantity', '-')) if entry.get('quantity', 0) > 0 else '-',
                            f"₹{entry.get('invoice_amount', 0):,.0f}" if entry.get('invoice_amount', 0) > 0 else '-',
                            f"₹{entry.get('payment_received', 0):,.0f}" if entry.get('payment_received', 0) > 0 else '-',
                            entry.get('payment_date', '-')[:10] if entry.get('payment_date') else '-',
                            f"₹{entry.get('running_balance', 0):,.0f}"
                        ])
                    led_table = Table(ledger_data, colWidths=[0.8*inch, 1.5*inch, 0.5*inch, 1*inch, 1*inch, 0.9*inch, 1*inch])
                    led_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 8),
                        ('FONT', (0, 1), (-1, -1), 'Helvetica', 7),
                        ('ALIGN', (2, 1), (-1, -1), 'RIGHT'),
                        ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.grey),
                        ('BOX', (0, 0), (-1, -1), 0.5, colors.black),
                    ]))
                    elements.append(led_table)
                
                doc.build(elements)
                buffer.seek(0)
                pdf_data = buffer.getvalue()
                
                # Send email
                msg = MIMEMultipart()
                msg['From'] = business_email
                msg['To'] = customer['email']
                msg['Subject'] = "Thanks for placing order with us! You are our valued customer."
                
                body = f"""Dear {customer['name']},

Thank you for your continued business with {business_name}!

Please find attached your customer ledger for the current month.

Summary:
- Total Business: ₹{summary['total_business']:,.2f}
- Total Received: ₹{summary['total_received']:,.2f}
- Outstanding Amount: ₹{summary['total_outstanding']:,.2f}

If you have any questions, please feel free to contact us.

Best regards,
{business_name}
"""
                
                msg.attach(MIMEText(body, 'plain'))
                
                # Attach PDF
                pdf_attachment = MIMEApplication(pdf_data, _subtype='pdf')
                pdf_attachment.add_header('Content-Disposition', 'attachment', filename=f'ledger_{customer["name"]}.pdf')
                msg.attach(pdf_attachment)
                
                # Send via SMTP (using Gmail as example - configure as needed)
                # Note: For production, use proper SMTP service or AWS SES
                try:
                    # This is a placeholder - actual SMTP configuration needed
                    # smtp_server = smtplib.SMTP('smtp.gmail.com', 587)
                    # smtp_server.starttls()
                    # smtp_server.login(business_email, settings.get('email_password'))
                    # smtp_server.send_message(msg)
                    # smtp_server.quit()
                    
                    # For now, just log that email would be sent
                    logger.info(f"Would send email to {customer['email']} for {customer['name']}")
                    sent_count += 1
                except Exception as email_error:
                    logger.error(f"Failed to send email to {customer['email']}: {str(email_error)}")
                    failed_emails.append(f"{customer['name']} - {str(email_error)}")
                    
            except Exception as customer_error:
                logger.error(f"Error processing customer {customer_id}: {str(customer_error)}")
                failed_emails.append(f"Customer {customer_id} - {str(customer_error)}")
        
        return {
            "message": f"Monthly ledgers processed for {sent_count} customers",
            "sent_count": sent_count,
            "failed": failed_emails,
            "note": "Email sending is configured but requires SMTP setup for actual delivery"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sending monthly ledgers: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error sending monthly ledgers: {str(e)}")

# ==================== PRODUCTS ====================

@api_router.post("/products", response_model=ProductResponse)
async def create_product(product: ProductBase, user: dict = Depends(get_current_user)):
    product_data = product.model_dump()
    product_data.update({
        "id": str(uuid.uuid4()),
        "user_id": user['user_id'],
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    await db.products.insert_one(product_data)
    return ProductResponse(**product_data)

@api_router.get("/products", response_model=List[ProductResponse])
async def get_products(user: dict = Depends(get_current_user)):
    products = await db.products.find({"user_id": user['user_id']}, {"_id": 0}).to_list(1000)
    
    # Calculate stock status for each product
    for product in products:
        available_qty = product.get('available_quantity', 0)
        reorder_level = product.get('reorder_level', 0)
        
        if reorder_level > 0:
            stock_percentage = (available_qty / reorder_level) * 100 if reorder_level > 0 else 100
            
            if available_qty <= reorder_level * 0.1:  # <= 10%
                product['stock_status'] = 'critical'
            elif available_qty <= reorder_level * 0.3:  # <= 30%
                product['stock_status'] = 'low'
            else:
                product['stock_status'] = 'healthy'
        else:
            product['stock_status'] = 'healthy'
    
    return [ProductResponse(**p) for p in products]

@api_router.put("/products/{product_id}")
async def update_product(
    product_id: str,
    product: ProductBase,
    user: dict = Depends(get_current_user)
):
    result = await db.products.update_one(
        {"id": product_id, "user_id": user['user_id']},
        {"$set": product.model_dump(exclude_unset=True)}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product updated successfully"}

@api_router.get("/inventory/dashboard")
async def get_inventory_dashboard(user: dict = Depends(get_current_user)):
    """Get inventory dashboard with critical stock and most ordered products"""
    
    # Get all products
    products = await db.products.find({"user_id": user['user_id']}, {"_id": 0}).to_list(1000)
    
    critical_products = []
    low_stock_products = []
    most_ordered_products = []
    
    for product in products:
        available_qty = product.get('available_quantity', 0)
        reorder_level = product.get('reorder_level', 0)
        total_ordered = product.get('total_ordered', 0)
        
        # Calculate stock status
        if reorder_level > 0:
            stock_percentage = (available_qty / reorder_level) * 100
            
            if available_qty <= reorder_level * 0.1:  # <= 10%
                product['stock_status'] = 'critical'
                product['stock_percentage'] = stock_percentage
                critical_products.append(product)
            elif available_qty <= reorder_level * 0.3:  # <= 30%
                product['stock_status'] = 'low'
                product['stock_percentage'] = stock_percentage
                low_stock_products.append(product)
        
        # Track ordered products
        if total_ordered > 0:
            product['total_ordered'] = total_ordered
            most_ordered_products.append(product)
    
    # Sort most ordered by quantity
    most_ordered_products.sort(key=lambda x: x.get('total_ordered', 0), reverse=True)
    
    # Get low stock alerts
    low_stock_alerts = []
    for product in critical_products + low_stock_products:
        available = product.get('available_quantity', 0)
        reorder = product.get('reorder_level', 0)
        
        if available <= reorder * 0.1:
            low_stock_alerts.append({
                "product_id": product['id'],
                "product_name": product['name'],
                "available_quantity": available,
                "reorder_level": reorder,
                "message": f"Your product {product['name']} has only {available} {product.get('unit', 'pcs')} left in stock. Please check and order accordingly."
            })
    
    return {
        "critical_products": critical_products[:10],  # Top 10 critical
        "low_stock_products": low_stock_products[:10],  # Top 10 low stock
        "most_ordered_products": most_ordered_products[:10],  # Top 10 most ordered
        "low_stock_alerts": low_stock_alerts,
        "total_products": len(products),
        "critical_count": len(critical_products),
        "low_stock_count": len(low_stock_products)
    }

@api_router.get("/inventory/alerts")
async def get_inventory_alerts(user: dict = Depends(get_current_user)):
    """Get current low stock alerts"""
    products = await db.products.find({"user_id": user['user_id']}, {"_id": 0}).to_list(1000)
    
    alerts = []
    for product in products:
        available = product.get('available_quantity', 0)
        reorder = product.get('reorder_level', 0)
        
        if reorder > 0 and available <= reorder * 0.1:  # <= 10%
            alerts.append({
                "product_id": product['id'],
                "product_name": product['name'],
                "available_quantity": available,
                "reorder_level": reorder,
                "unit": product.get('unit', 'pcs'),
                "message": f"Your product {product['name']} has only {available} {product.get('unit', 'pcs')} left in stock. Please check and order accordingly.",
                "severity": "critical",
                "created_at": datetime.now(timezone.utc).isoformat()
            })
    
    return {"alerts": alerts, "count": len(alerts)}

@api_router.delete("/products/{product_id}")
async def delete_product(product_id: str, user: dict = Depends(get_current_user)):
    result = await db.products.delete_one({"id": product_id, "user_id": user['user_id']})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product deleted successfully"}

# ==================== INVOICES ====================

@api_router.post("/invoices", response_model=InvoiceResponse)
async def create_invoice(
    invoice_data: InvoiceCreate,
    user: dict = Depends(get_current_user)
):
    subtotal = sum(item.amount for item in invoice_data.items)
    
    gst_rate = 0.18
    
    if invoice_data.customer_gstin:
        igst = round(subtotal * gst_rate, 2)
        cgst = 0.0
        sgst = 0.0
    else:
        cgst = round(subtotal * (gst_rate / 2), 2)
        sgst = round(subtotal * (gst_rate / 2), 2)
        igst = 0.0
    
    total_gst = cgst + sgst + igst
    total_amount = subtotal + total_gst
    
    invoice_count = await db.invoices.count_documents({"user_id": user['user_id']})
    invoice_number = f"INV-{user['user_id'][:8].upper()}-{invoice_count + 1:04d}"
    
    # Auto-create or update customer
    customer_id = invoice_data.customer_id
    if not customer_id and invoice_data.customer_name:
        # Check if customer exists by name
        existing_customer = await db.customers.find_one({
            "user_id": user['user_id'],
            "name": invoice_data.customer_name
        }, {"_id": 0})
        
        if existing_customer:
            customer_id = existing_customer['id']
            # Update total purchases and email
            await db.customers.update_one(
                {"id": customer_id},
                {
                    "$inc": {"total_purchases": total_amount},
                    "$set": {"email": invoice_data.customer_email}
                }
            )
        else:
            # Create new customer
            customer_id = str(uuid.uuid4())
            new_customer = {
                "id": customer_id,
                "user_id": user['user_id'],
                "name": invoice_data.customer_name,
                "email": invoice_data.customer_email,
                "gstin": invoice_data.customer_gstin,
                "address": invoice_data.customer_address,
                "total_purchases": total_amount,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.customers.insert_one(new_customer)
            logger.info(f"Auto-created customer: {invoice_data.customer_name} (ID: {customer_id})")
    elif customer_id:
        # Update existing customer's total purchases and email
        await db.customers.update_one(
            {"id": customer_id, "user_id": user['user_id']},
            {
                "$inc": {"total_purchases": total_amount},
                "$set": {"email": invoice_data.customer_email}
            }
        )
    
    invoice = {
        "id": str(uuid.uuid4()),
        "user_id": user['user_id'],
        "invoice_number": invoice_number,
        "invoice_date": datetime.now(timezone.utc).isoformat(),
        "customer_id": customer_id,
        "customer_name": invoice_data.customer_name,
        "customer_email": invoice_data.customer_email,
        "customer_gstin": invoice_data.customer_gstin,
        "customer_address": invoice_data.customer_address,
        "items": [item.model_dump() for item in invoice_data.items],
        "subtotal": subtotal,
        "cgst": cgst,
        "sgst": sgst,
        "igst": igst,
        "total_gst": total_gst,
        "total_amount": total_amount,
        "notes": invoice_data.notes,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    # INVENTORY MANAGEMENT: Deduct quantities from products
    for item in invoice_data.items:
        # Try to find product by name
        product = await db.products.find_one({
            "user_id": user['user_id'],
            "name": item.product_name
        }, {"_id": 0})
        
        if product:
            # Deduct quantity and increment total_ordered
            new_available = product.get('available_quantity', 0) - item.quantity
            new_total_ordered = product.get('total_ordered', 0) + item.quantity
            
            await db.products.update_one(
                {"id": product['id']},
                {
                    "$set": {"available_quantity": max(0, new_available)},  # Don't go negative
                    "$inc": {"total_ordered": item.quantity}
                }
            )
            
            logger.info(f"Product '{item.product_name}': deducted {item.quantity}, new available: {new_available}")
            
            # Check if stock is critical (<=10% of reorder level)
            reorder_level = product.get('reorder_level', 0)
            if reorder_level > 0 and new_available <= reorder_level * 0.1:
                logger.warning(f"CRITICAL STOCK ALERT: {item.product_name} - Available: {new_available}, Reorder: {reorder_level}")
                # Store alert in database for retrieval
                alert = {
                    "id": str(uuid.uuid4()),
                    "user_id": user['user_id'],
                    "product_id": product['id'],
                    "product_name": product['name'],
                    "available_quantity": new_available,
                    "reorder_level": reorder_level,
                    "message": f"Your product {product['name']} has only {new_available} {product.get('unit', 'pcs')} left in stock. Please check and order accordingly.",
                    "severity": "critical",
                    "read": False,
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
                await db.inventory_alerts.insert_one(alert)
    
    await db.invoices.insert_one(invoice)
    logger.info(f"Invoice created: {invoice_number} for customer: {invoice_data.customer_name}, Amount: ₹{total_amount}")
    
    return InvoiceResponse(**invoice)

@api_router.get("/invoices", response_model=List[InvoiceResponse])
async def get_invoices(
    skip: int = 0,
    limit: int = 50,
    user: dict = Depends(get_current_user)
):
    invoices = await db.invoices.find(
        {"user_id": user['user_id']},
        {"_id": 0}
    ).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    return [InvoiceResponse(**inv) for inv in invoices]

@api_router.get("/invoices/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(invoice_id: str, user: dict = Depends(get_current_user)):
    invoice = await db.invoices.find_one({"id": invoice_id, "user_id": user['user_id']}, {"_id": 0})
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return InvoiceResponse(**invoice)

# ==================== DASHBOARD ====================

@api_router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(user: dict = Depends(get_current_user)):
    total_bills = await db.bills.count_documents({"user_id": user['user_id']})
    total_customers = await db.customers.count_documents({"user_id": user['user_id']})
    
    bills = await db.bills.find({"user_id": user['user_id']}, {"_id": 0}).to_list(1000)
    
    total_sales = 0.0
    total_gst = 0.0
    monthly_sales = 0.0
    monthly_gst = 0.0
    
    current_month = datetime.now(timezone.utc).month
    current_year = datetime.now(timezone.utc).year
    
    for bill in bills:
        data = bill.get('extracted_data', {})
        if data:
            amount = data.get('total_amount', 0) or 0
            gst = data.get('total_gst', 0) or 0
            total_sales += amount
            total_gst += gst
            
            bill_date = datetime.fromisoformat(bill['upload_date'])
            if bill_date.month == current_month and bill_date.year == current_year:
                monthly_sales += amount
                monthly_gst += gst
    
    recent_bills_data = await db.bills.find(
        {"user_id": user['user_id']},
        {"_id": 0}
    ).sort("upload_date", -1).limit(5).to_list(5)
    
    recent_bills = [BillResponse(**bill) for bill in recent_bills_data]
    
    return DashboardStats(
        total_bills=total_bills,
        total_customers=total_customers,
        total_sales=round(total_sales, 2),
        total_gst=round(total_gst, 2),
        monthly_sales=round(monthly_sales, 2),
        monthly_gst=round(monthly_gst, 2),
        recent_bills=recent_bills
    )

# ==================== SUBSCRIPTION ====================

@api_router.post("/subscription/create-order")
async def create_subscription_order(
    order: SubscriptionOrder,
    user: dict = Depends(get_current_user)
):
    """Create Razorpay order for subscription"""
    if not razorpay_client:
        raise HTTPException(status_code=500, detail="Payment gateway not configured")
    
    pricing = {
        "pro": {"monthly": 49900, "yearly": 499900},
        "business": {"monthly": 99900, "yearly": 999900}
    }
    
    amount = pricing.get(order.plan, {}).get(order.billing_cycle, 0)
    if amount == 0:
        raise HTTPException(status_code=400, detail="Invalid plan or billing cycle")
    
    try:
        razorpay_order = razorpay_client.order.create({
            "amount": amount,
            "currency": "INR",
            "payment_capture": 1
        })
        
        transaction = {
            "id": str(uuid.uuid4()),
            "user_id": user['user_id'],
            "order_id": razorpay_order['id'],
            "plan": order.plan,
            "billing_cycle": order.billing_cycle,
            "amount": amount,
            "status": "created",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.transactions.insert_one(transaction)
        
        return {
            "order_id": razorpay_order['id'],
            "amount": amount,
            "currency": "INR",
            "key_id": razorpay_key_id
        }
    except Exception as e:
        logger.error(f"Error creating Razorpay order: {str(e)}")
        raise HTTPException(status_code=500, detail="Error creating payment order")

@api_router.post("/subscription/verify")
async def verify_subscription(
    payment_id: str = Form(...),
    order_id: str = Form(...),
    signature: str = Form(...),
    user: dict = Depends(get_current_user)
):
    """Verify Razorpay payment"""
    if not razorpay_client:
        raise HTTPException(status_code=500, detail="Payment gateway not configured")
    
    try:
        razorpay_client.utility.verify_payment_signature({
            'razorpay_order_id': order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature
        })
        
        transaction = await db.transactions.find_one({"order_id": order_id}, {"_id": 0})
        if not transaction:
            raise HTTPException(status_code=404, detail="Transaction not found")
        
        await db.transactions.update_one(
            {"order_id": order_id},
            {"$set": {"status": "completed", "payment_id": payment_id}}
        )
        
        await db.users.update_one(
            {"user_id": user['user_id']},
            {"$set": {"subscription_plan": transaction['plan']}}
        )
        
        return {"message": "Subscription activated successfully", "plan": transaction['plan']}
        
    except razorpay.errors.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid payment signature")
    except Exception as e:
        logger.error(f"Error verifying payment: {str(e)}")
        raise HTTPException(status_code=500, detail="Error verifying payment")

# ==================== ANALYSIS ====================

@api_router.get("/analysis/summary")
async def get_analysis_summary(
    type: str,
    start_date: str,
    end_date: str,
    user: dict = Depends(get_current_user)
):
    """Get analysis summary for selected data type and date range"""
    try:
        # Parse dates
        start = datetime.fromisoformat(start_date).replace(tzinfo=timezone.utc)
        end = datetime.fromisoformat(end_date).replace(hour=23, minute=59, second=59, tzinfo=timezone.utc)
        
        result = {
            "total_amount": 0.0,
            "count": 0,
            "breakdown": {}
        }
        
        if type == "invoices":
            # Query invoices
            invoices = await db.invoices.find({
                "user_id": user['user_id'],
                "invoice_date": {
                    "$gte": start.isoformat(),
                    "$lte": end.isoformat()
                }
            }, {"_id": 0}).to_list(1000)
            
            result["count"] = len(invoices)
            result["total_amount"] = sum(inv.get("total_amount", 0) for inv in invoices)
            
            # Daily breakdown
            daily_map = {}
            customer_map = {}
            for inv in invoices:
                date_key = inv["invoice_date"][:10]
                daily_map[date_key] = daily_map.get(date_key, {"total": 0, "count": 0})
                daily_map[date_key]["total"] += inv.get("total_amount", 0)
                daily_map[date_key]["count"] += 1
                
                customer = inv.get("customer_name", "Unknown")
                customer_map[customer] = customer_map.get(customer, {"total": 0, "count": 0})
                customer_map[customer]["total"] += inv.get("total_amount", 0)
                customer_map[customer]["count"] += 1
            
            result["breakdown"]["daily"] = [
                {"date": date, "total": data["total"], "count": data["count"]}
                for date, data in sorted(daily_map.items())
            ]
            result["breakdown"]["by_customer"] = [
                {"customer": cust, "total": data["total"], "count": data["count"]}
                for cust, data in sorted(customer_map.items(), key=lambda x: x[1]["total"], reverse=True)
            ][:10]  # Top 10
            
        elif type == "bills":
            # Query bills (purchases/ledger)
            bills = await db.bills.find({
                "user_id": user['user_id'],
                "upload_date": {
                    "$gte": start.isoformat(),
                    "$lte": end.isoformat()
                }
            }, {"_id": 0}).to_list(1000)
            
            result["count"] = len(bills)
            
            # Calculate total from extracted data
            daily_map = {}
            for bill in bills:
                extracted = bill.get("extracted_data", {})
                amount = extracted.get("total_amount", 0) or 0
                result["total_amount"] += amount
                
                date_key = bill["upload_date"][:10]
                daily_map[date_key] = daily_map.get(date_key, {"total": 0, "count": 0})
                daily_map[date_key]["total"] += amount
                daily_map[date_key]["count"] += 1
            
            result["breakdown"]["daily"] = [
                {"date": date, "total": data["total"], "count": data["count"]}
                for date, data in sorted(daily_map.items())
            ]
            
        elif type == "expenses":
            # Query expenses (placeholder - returns empty for now)
            # This will be implemented when expense feature is fully built
            result["count"] = 0
            result["total_amount"] = 0.0
            result["breakdown"]["daily"] = []
            result["breakdown"]["by_category"] = []
        
        return result
        
    except Exception as e:
        logger.error(f"Error in analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")

# ==================== OMC MODULE INTEGRATION ====================
# Import OMC functions and register endpoints
import sys
sys.path.append(str(ROOT_DIR))
from omc_module import (
    OMCStatus, PurchaseOrderCreate, PurchaseOrderResponse,
    OMCResponse, OMCUpdateStatus, EWBCreate, EWBResponse,
    LRCreate, LRResponse, OMCInvoiceCreate, PaymentRecordCreate,
    GRNCreate, GRNResponse,
    extract_po_from_document, extract_grn_from_document, calculate_total_from_items
)

# ==================== PO ENDPOINTS ====================

@api_router.post("/omc/purchase-orders", response_model=PurchaseOrderResponse)
async def create_purchase_order_api(po: PurchaseOrderCreate, user: dict = Depends(get_current_user)):
    """Create Purchase Order manually"""
    try:
        total_amount = calculate_total_from_items([item.model_dump() for item in po.items])
        
        po_data = {
            "id": str(uuid.uuid4()),
            "user_id": user['user_id'],
            "buyer_name": po.buyer_name,
            "po_number": po.po_number,
            "items": [item.model_dump() for item in po.items],
            "total_amount": total_amount,
            "expected_dispatch_date": po.expected_dispatch_date,
            "payment_terms": po.payment_terms,
            "buyer_address": po.buyer_address,
            "buyer_contact": po.buyer_contact,
            "notes": po.notes,
            "extraction_confidence": 1.0,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.purchase_orders.insert_one(po_data)
        
        # Auto-create OMC record
        omc_data = {
            "id": str(uuid.uuid4()),
            "user_id": user['user_id'],
            "po_id": po_data['id'],
            "status": OMCStatus.PO_CAPTURED,
            "total_amount": total_amount,
            "paid_amount": 0.0,
            "outstanding_amount": total_amount,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "status_timeline": [{
                "status": OMCStatus.PO_CAPTURED,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "notes": "PO created"
            }]
        }
        await db.omc_records.insert_one(omc_data)
        
        return PurchaseOrderResponse(**po_data)
    
    except Exception as e:
        logger.error(f"Error creating PO: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/omc/purchase-orders/upload")
async def upload_po_from_file_api(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    """Upload PO from file (PDF/Image) - AI extraction with plan limits"""
    
    # Get username for superuser check
    user_doc = await db.users.find_one({"user_id": user['user_id']}, {"_id": 0, "username": 1})
    username = user_doc.get("username") if user_doc else None
    
    # Check upload limit based on plan
    upload_check = await check_upload_limit(db, user['user_id'], username)
    
    if not upload_check["allowed"]:
        if upload_check.get("reason") == "upgrade_required":
            raise HTTPException(
                status_code=403,
                detail={
                    "message": upload_check["message"],
                    "plan_level": upload_check["plan_level"],
                    "upgrade_required": True
                }
            )
        else:
            raise HTTPException(
                status_code=429,
                detail={
                    "message": f"Daily upload limit ({upload_check['limit']}) reached. Please use manual entry or upgrade your plan.",
                    "limit": upload_check["limit"],
                    "used": upload_check.get("uploads_used", 0),
                    "plan_level": upload_check["plan_level"]
                }
            )
    
    allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'application/pdf']
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type")
    
    try:
        file_content = await file.read()
        file_type = 'pdf' if file.content_type == 'application/pdf' else 'image'
        
        # Save raw file
        file_id = str(uuid.uuid4())
        file_ext = file.filename.split('.')[-1] if '.' in file.filename else 'pdf'
        file_path = UPLOADS_DIR / f"po_{file_id}.{file_ext}"
        with open(file_path, 'wb') as f:
            f.write(file_content)
        
        # Extract PO data using AI
        extracted = await extract_po_from_document(file_content, file_type)
        
        confidence = extracted.get('confidence_score', 0.0)
        
        # Create PO record
        items = extracted.get('items', [])
        total_amount = calculate_total_from_items(items)
        
        po_data = {
            "id": str(uuid.uuid4()),
            "user_id": user['user_id'],
            "buyer_name": extracted.get('buyer_name', 'Unknown'),
            "po_number": extracted.get('po_number', f"PO-{file_id[:8]}"),
            "items": items,
            "total_amount": total_amount,
            "expected_dispatch_date": extracted.get('expected_dispatch_date', 
                                                     (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()),
            "payment_terms": extracted.get('payment_terms'),
            "raw_file_path": str(file_path),
            "extraction_confidence": confidence,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.purchase_orders.insert_one(po_data)
        
        # Auto-create OMC
        omc_data = {
            "id": str(uuid.uuid4()),
            "user_id": user['user_id'],
            "po_id": po_data['id'],
            "status": OMCStatus.PO_CAPTURED,
            "total_amount": total_amount,
            "paid_amount": 0.0,
            "outstanding_amount": total_amount,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "status_timeline": [{
                "status": OMCStatus.PO_CAPTURED,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "notes": f"PO captured from file (confidence: {confidence:.0%})"
            }]
        }
        await db.omc_records.insert_one(omc_data)
        
        # Increment upload count for plan tracking
        await increment_upload_count(db, user['user_id'])
        
        return {
            "message": "PO uploaded and extracted",
            "po_id": po_data['id'],
            "omc_id": omc_data['id'],
            "confidence": confidence,
            "needs_review": confidence < 0.7
        }
    
    except Exception as e:
        logger.error(f"Error uploading PO: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/omc/purchase-orders", response_model=List[PurchaseOrderResponse])
async def get_purchase_orders_api(user: dict = Depends(get_current_user), skip: int = 0, limit: int = 50):
    """Get all Purchase Orders"""
    pos = await db.purchase_orders.find(
        {"user_id": user['user_id']},
        {"_id": 0}
    ).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    return [PurchaseOrderResponse(**po) for po in pos]

@api_router.get("/omc/purchase-orders/{po_id}", response_model=PurchaseOrderResponse)
async def get_purchase_order_api(po_id: str, user: dict = Depends(get_current_user)):
    """Get single Purchase Order"""
    po = await db.purchase_orders.find_one({"id": po_id, "user_id": user['user_id']}, {"_id": 0})
    if not po:
        raise HTTPException(status_code=404, detail="PO not found")
    return PurchaseOrderResponse(**po)

@api_router.put("/omc/purchase-orders/{po_id}", response_model=PurchaseOrderResponse)
async def update_purchase_order_api(po_id: str, po_update: PurchaseOrderCreate, user: dict = Depends(get_current_user)):
    """Update a Purchase Order"""
    # Check if PO exists and belongs to user
    existing_po = await db.purchase_orders.find_one({"id": po_id, "user_id": user['user_id']}, {"_id": 0})
    if not existing_po:
        raise HTTPException(status_code=404, detail="PO not found")
    
    try:
        # Calculate new total from items
        items = po_update.items if hasattr(po_update, 'items') and po_update.items else []
        total_amount = calculate_total_from_items(items)
        
        # Prepare update data
        update_data = po_update.model_dump(exclude_unset=True)
        update_data['total_amount'] = total_amount
        update_data['updated_at'] = datetime.now(timezone.utc).isoformat()
        
        # Update PO
        await db.purchase_orders.update_one(
            {"id": po_id, "user_id": user['user_id']},
            {"$set": update_data}
        )
        
        # Update associated OMC record total if exists
        omc = await db.omc_records.find_one({"po_id": po_id, "user_id": user['user_id']}, {"_id": 0})
        if omc:
            outstanding = total_amount - omc.get('paid_amount', 0)
            await db.omc_records.update_one(
                {"id": omc['id']},
                {"$set": {
                    "total_amount": total_amount,
                    "outstanding_amount": outstanding,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
        
        # Return updated PO
        updated_po = await db.purchase_orders.find_one({"id": po_id}, {"_id": 0})
        return PurchaseOrderResponse(**updated_po)
    
    except Exception as e:
        logger.error(f"Error updating PO: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.delete("/omc/purchase-orders/{po_id}")
async def delete_purchase_order_api(po_id: str, user: dict = Depends(get_current_user)):
    """Delete a Purchase Order and associated OMC record"""
    # Check if PO exists and belongs to user
    po = await db.purchase_orders.find_one({"id": po_id, "user_id": user['user_id']}, {"_id": 0})
    if not po:
        raise HTTPException(status_code=404, detail="PO not found")
    
    # Check if there's an OMC record associated
    omc = await db.omc_records.find_one({"po_id": po_id, "user_id": user['user_id']}, {"_id": 0})
    
    # Don't allow deletion if OMC has progressed beyond PO_CAPTURED
    if omc and omc.get('status') != 'PO_CAPTURED':
        raise HTTPException(
            status_code=400, 
            detail=f"Cannot delete PO. Order is in {omc.get('status')} status. Only POs in 'PO_CAPTURED' status can be deleted."
        )
    
    try:
        # Delete the PO file if exists
        if po.get('raw_file_path'):
            file_path = Path(po['raw_file_path'])
            if file_path.exists():
                file_path.unlink()
        
        # Delete OMC record if exists
        if omc:
            await db.omc_records.delete_one({"id": omc['id']})
        
        # Delete PO record
        await db.purchase_orders.delete_one({"id": po_id})
        
        return {"message": "Purchase Order deleted successfully"}
    
    except Exception as e:
        logger.error(f"Error deleting PO: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to delete PO")


# ==================== OMC ENDPOINTS ====================

@api_router.get("/omc/records", response_model=List[OMCResponse])
async def get_omc_records_api(user: dict = Depends(get_current_user), tab: Optional[str] = None, skip: int = 0, limit: int = 100):
    """Get OMC records with smart tab-based filtering
    
    Tab-wise pending logic (STRICT - one PO in one tab only):
    - all: Show all records
    - PO_RECEIVED: POs not yet marked Ready (status = PO_CAPTURED)
    - READY: Packed but invoice not generated (status = READY)
    - INVOICED: Invoice created but not dispatched (status = INVOICED)
    - DISPATCHED: Dispatched but LR not uploaded (status = DISPATCHED)
    - LR: LR uploaded but goods not received (status = LR_UPLOADED)
    - RECEIVED: Goods received but GRN not completed (status = GOODS_RECEIVED)
    - GRN: GRN completed, payment pending (status = GRN_COMPLETED, outstanding > 0)
    - PART_PAID: Partial payment made (status = PARTIALLY_PAID OR (paid_amount > 0 AND paid_amount < total_amount))
    - PAID: Fully paid (status = PAID OR paid_amount >= total_amount)
    """
    query = {"user_id": user['user_id']}
    
    if tab and tab != 'all':
        # Map frontend tab keys to backend filtering logic
        if tab == 'PO_RECEIVED':
            query["status"] = OMCStatus.PO_CAPTURED
        elif tab == 'READY':
            query["status"] = OMCStatus.READY
        elif tab == 'INVOICED':
            query["status"] = OMCStatus.INVOICED
        elif tab == 'DISPATCHED':
            query["status"] = OMCStatus.DISPATCHED
        elif tab == 'LR':
            query["status"] = OMCStatus.LR_UPLOADED
        elif tab == 'RECEIVED':
            query["status"] = OMCStatus.GOODS_RECEIVED
        elif tab == 'GRN':
            query["status"] = OMCStatus.GRN_COMPLETED
        elif tab == 'PART_PAID':
            # Part paid: PARTIALLY_PAID status OR any record with partial payment
            query["status"] = OMCStatus.PARTIALLY_PAID
        elif tab == 'PAID':
            query["status"] = OMCStatus.PAID
    
    omcs = await db.omc_records.find(query, {"_id": 0})\
        .sort("updated_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Additional client-side filtering for part-paid logic
    if tab == 'PART_PAID':
        # Include any OMC where paid_amount > 0 but < total_amount
        filtered_omcs = []
        for omc in omcs:
            paid = omc.get('paid_amount', 0)
            total = omc.get('total_amount', 0)
            if paid > 0 and paid < total:
                filtered_omcs.append(omc)
        omcs = filtered_omcs
    elif tab == 'PAID':
        # Only show fully paid orders
        filtered_omcs = []
        for omc in omcs:
            paid = omc.get('paid_amount', 0)
            total = omc.get('total_amount', 0)
            if paid >= total and total > 0:
                filtered_omcs.append(omc)
        omcs = filtered_omcs
    
    return [OMCResponse(**omc) for omc in omcs]

@api_router.get("/omc/records/{omc_id}", response_model=OMCResponse)
async def get_omc_record_api(omc_id: str, user: dict = Depends(get_current_user)):
    """Get single OMC record"""
    omc = await db.omc_records.find_one({"id": omc_id, "user_id": user['user_id']}, {"_id": 0})
    if not omc:
        raise HTTPException(status_code=404, detail="OMC record not found")
    return OMCResponse(**omc)

@api_router.get("/omc/records/{omc_id}/export-pdf")
async def export_omc_complete_pdf(omc_id: str, user: dict = Depends(get_current_user)):
    """Export complete OMC process as PDF"""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
        from fastapi.responses import StreamingResponse
        import io
        
        # Get OMC record
        omc = await db.omc_records.find_one({"id": omc_id, "user_id": user['user_id']}, {"_id": 0})
        if not omc:
            raise HTTPException(status_code=404, detail="OMC record not found")
        
        # Get related data
        po = await db.purchase_orders.find_one({"id": omc.get('po_id')}, {"_id": 0}) if omc.get('po_id') else None
        invoice = await db.invoices.find_one({"id": omc.get('invoice_id')}, {"_id": 0}) if omc.get('invoice_id') else None
        ewb = await db.ewb_records.find_one({"omc_id": omc_id}, {"_id": 0})
        lr = await db.lr_records.find_one({"omc_id": omc_id}, {"_id": 0})
        grn = await db.omc_records.find_one({"id": omc_id}, {"_id": 0, "grn_data": 1})
        payments = await db.payment_records.find({"omc_id": omc_id}, {"_id": 0}).to_list(100)
        
        # Create PDF
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
        elements = []
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=20, textColor=colors.HexColor('#1a1a1a'), spaceAfter=20, alignment=TA_CENTER)
        heading_style = ParagraphStyle('Heading', parent=styles['Heading2'], fontSize=14, textColor=colors.HexColor('#2563eb'), spaceAfter=10)
        
        # Title
        elements.append(Paragraph("Order Management Cycle - Complete Report", title_style))
        elements.append(Spacer(1, 0.3*inch))
        
        # OMC Summary
        elements.append(Paragraph("OMC Summary", heading_style))
        omc_data = [
            ["Status:", omc.get('status', 'N/A')],
            ["Total Amount:", f"₹{omc.get('total_amount', 0):,.2f}"],
            ["Paid Amount:", f"₹{omc.get('paid_amount', 0):,.2f}"],
            ["Outstanding:", f"₹{omc.get('outstanding_amount', 0):,.2f}"],
            ["Created:", omc.get('created_at', 'N/A')[:10]]
        ]
        omc_table = Table(omc_data, colWidths=[2*inch, 4*inch])
        omc_table.setStyle(TableStyle([
            ('FONT', (0, 0), (0, -1), 'Helvetica-Bold', 10),
            ('FONT', (1, 0), (1, -1), 'Helvetica', 10),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(omc_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Purchase Order
        if po:
            elements.append(Paragraph("Purchase Order", heading_style))
            po_data = [
                ["PO Number:", po.get('po_number', 'N/A')],
                ["Buyer:", po.get('buyer_name', 'N/A')],
                ["Expected Dispatch:", po.get('expected_dispatch_date', 'N/A')[:10] if po.get('expected_dispatch_date') else 'N/A'],
                ["Payment Terms:", po.get('payment_terms', 'N/A')]
            ]
            po_table = Table(po_data, colWidths=[2*inch, 4*inch])
            po_table.setStyle(TableStyle([
                ('FONT', (0, 0), (0, -1), 'Helvetica-Bold', 10),
                ('FONT', (1, 0), (1, -1), 'Helvetica', 10),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]))
            elements.append(po_table)
            elements.append(Spacer(1, 0.2*inch))
        
        # Invoice
        if invoice:
            elements.append(Paragraph("Invoice Details", heading_style))
            inv_data = [
                ["Invoice Number:", invoice.get('invoice_number', 'N/A')],
                ["Customer:", invoice.get('customer_name', 'N/A')],
                ["Date:", invoice.get('invoice_date', 'N/A')[:10] if invoice.get('invoice_date') else 'N/A'],
                ["Subtotal:", f"₹{invoice.get('subtotal', 0):,.2f}"],
                ["GST:", f"₹{invoice.get('total_gst', 0):,.2f}"],
                ["Total Amount:", f"₹{invoice.get('total_amount', 0):,.2f}"]
            ]
            inv_table = Table(inv_data, colWidths=[2*inch, 4*inch])
            inv_table.setStyle(TableStyle([
                ('FONT', (0, 0), (0, -1), 'Helvetica-Bold', 10),
                ('FONT', (1, 0), (1, -1), 'Helvetica', 10),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]))
            elements.append(inv_table)
            elements.append(Spacer(1, 0.2*inch))
        
        # E-Way Bill
        if ewb:
            elements.append(Paragraph("E-Way Bill", heading_style))
            ewb_data = [
                ["EWB Number:", ewb.get('ewb_number', 'N/A')],
                ["Valid From:", ewb.get('valid_from', 'N/A')[:10] if ewb.get('valid_from') else 'N/A'],
                ["Valid Until:", ewb.get('valid_until', 'N/A')[:10] if ewb.get('valid_until') else 'N/A'],
                ["Vehicle Number:", ewb.get('vehicle_number', 'N/A')]
            ]
            ewb_table = Table(ewb_data, colWidths=[2*inch, 4*inch])
            ewb_table.setStyle(TableStyle([
                ('FONT', (0, 0), (0, -1), 'Helvetica-Bold', 10),
                ('FONT', (1, 0), (1, -1), 'Helvetica', 10),
            ]))
            elements.append(ewb_table)
            elements.append(Spacer(1, 0.2*inch))
        
        # Lorry Receipt
        if lr:
            elements.append(Paragraph("Lorry Receipt", heading_style))
            lr_data = [
                ["LR Number:", lr.get('lr_number', 'N/A')],
                ["Date:", lr.get('lr_date', 'N/A')[:10] if lr.get('lr_date') else 'N/A'],
                ["Vehicle:", lr.get('vehicle_number', 'N/A')],
                ["Driver:", lr.get('driver_name', 'N/A')],
                ["Transport Mode:", lr.get('transport_mode', 'N/A')]
            ]
            lr_table = Table(lr_data, colWidths=[2*inch, 4*inch])
            lr_table.setStyle(TableStyle([
                ('FONT', (0, 0), (0, -1), 'Helvetica-Bold', 10),
                ('FONT', (1, 0), (1, -1), 'Helvetica', 10),
            ]))
            elements.append(lr_table)
            elements.append(Spacer(1, 0.2*inch))
        
        # GRN
        if grn and grn.get('grn_data'):
            grn_data_dict = grn.get('grn_data', {})
            elements.append(Paragraph("Goods Receipt Note", heading_style))
            grn_data = [
                ["GRN Number:", grn_data_dict.get('grn_number', 'N/A')],
                ["Receipt Date:", grn_data_dict.get('receipt_date', 'N/A')[:10] if grn_data_dict.get('receipt_date') else 'N/A'],
                ["Status:", grn_data_dict.get('status', 'N/A')]
            ]
            grn_table = Table(grn_data, colWidths=[2*inch, 4*inch])
            grn_table.setStyle(TableStyle([
                ('FONT', (0, 0), (0, -1), 'Helvetica-Bold', 10),
                ('FONT', (1, 0), (1, -1), 'Helvetica', 10),
            ]))
            elements.append(grn_table)
            elements.append(Spacer(1, 0.2*inch))
        
        # Payments
        if payments:
            elements.append(Paragraph("Payment History", heading_style))
            payment_data = [["Date", "Amount", "Method", "Reference"]]
            for payment in payments:
                payment_data.append([
                    payment.get('payment_date', 'N/A')[:10],
                    f"₹{payment.get('amount', 0):,.2f}",
                    payment.get('payment_method', 'N/A'),
                    payment.get('reference', 'N/A')
                ])
            payment_table = Table(payment_data, colWidths=[1.5*inch, 1.5*inch, 1.5*inch, 1.5*inch])
            payment_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4a4a4a')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 10),
                ('FONT', (0, 1), (-1, -1), 'Helvetica', 9),
                ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
                ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.grey),
                ('BOX', (0, 0), (-1, -1), 0.5, colors.black),
            ]))
            elements.append(payment_table)
        
        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        
        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=omc_report_{omc.get('id', 'report')[:8]}.pdf"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting OMC PDF: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error exporting PDF: {str(e)}")

@api_router.put("/omc/records/{omc_id}/status")
async def update_omc_status_api(omc_id: str, update: OMCUpdateStatus, user: dict = Depends(get_current_user)):
    """Update OMC status"""
    omc = await db.omc_records.find_one({"id": omc_id, "user_id": user['user_id']}, {"_id": 0})
    if not omc:
        raise HTTPException(status_code=404, detail="OMC record not found")
    
    # Validate status transition
    if not OMCStatus.validate_transition(omc['status'], update.status):
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid status transition from {omc['status']} to {update.status}"
        )
    
    # Update status
    timeline_entry = {
        "status": update.status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "notes": update.notes or f"Status updated to {update.status}"
    }
    
    await db.omc_records.update_one(
        {"id": omc_id},
        {
            "$set": {
                "status": update.status,
                "updated_at": datetime.now(timezone.utc).isoformat()
            },
            "$push": {"status_timeline": timeline_entry}
        }
    )
    
    return {"message": "Status updated successfully", "new_status": update.status}

@api_router.post("/omc/{omc_id}/revert-stage")
async def revert_omc_stage_api(omc_id: str, user: dict = Depends(get_current_user)):
    """Revert OMC to previous stage for editing"""
    omc = await db.omc_records.find_one({"id": omc_id, "user_id": user['user_id']}, {"_id": 0})
    if not omc:
        raise HTTPException(status_code=404, detail="OMC record not found")
    
    current_status = omc['status']
    
    # Define reverse transitions (what stage to go back to)
    reverse_transitions = {
        OMCStatus.READY: OMCStatus.PO_CAPTURED,
        OMCStatus.INVOICED: OMCStatus.READY,
        OMCStatus.DISPATCHED: OMCStatus.INVOICED,
        OMCStatus.LR_UPLOADED: OMCStatus.DISPATCHED,
        OMCStatus.GOODS_RECEIVED: OMCStatus.LR_UPLOADED,
        OMCStatus.GRN_COMPLETED: OMCStatus.GOODS_RECEIVED,
        OMCStatus.PARTIALLY_PAID: OMCStatus.GRN_COMPLETED,
        OMCStatus.PAID: OMCStatus.PARTIALLY_PAID,
    }
    
    if current_status not in reverse_transitions:
        raise HTTPException(
            status_code=400, 
            detail=f"Cannot revert from {current_status} stage"
        )
    
    # Don't allow reverting if fully paid
    if current_status == OMCStatus.PAID and omc.get('outstanding_amount', 0) == 0:
        raise HTTPException(
            status_code=400,
            detail="Cannot revert fully paid orders. Please contact support if changes are needed."
        )
    
    previous_status = reverse_transitions[current_status]
    
    # Update status
    timeline_entry = {
        "status": previous_status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "notes": f"Reverted from {current_status} to {previous_status} for editing"
    }
    
    await db.omc_records.update_one(
        {"id": omc_id},
        {
            "$set": {
                "status": previous_status,
                "updated_at": datetime.now(timezone.utc).isoformat()
            },
            "$push": {"status_timeline": timeline_entry}
        }
    )
    
    return {
        "message": "Stage reverted successfully",
        "previous_status": current_status,
        "current_status": previous_status,
        "note": "You can now make changes to the previous stage"
    }

# ==================== E-WAY BILL ENDPOINTS ====================

@api_router.post("/omc/ewb", response_model=EWBResponse)
async def create_ewb_api(ewb: EWBCreate, user: dict = Depends(get_current_user)):
    """Create E-Way Bill"""
    # Validate EWB number (12 digits)
    if not ewb.ewb_number.isdigit() or len(ewb.ewb_number) != 12:
        raise HTTPException(status_code=400, detail="EWB number must be 12 digits")
    
    # Check if OMC exists
    omc = await db.omc_records.find_one({"id": ewb.omc_id, "user_id": user['user_id']})
    if not omc:
        raise HTTPException(status_code=404, detail="OMC record not found")
    
    ewb_data = {
        "id": str(uuid.uuid4()),
        "user_id": user['user_id'],
        "omc_id": ewb.omc_id,
        "ewb_number": ewb.ewb_number,
        "invoice_id": ewb.invoice_id,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.ewb_records.insert_one(ewb_data)
    
    # Link to OMC
    await db.omc_records.update_one(
        {"id": ewb.omc_id},
        {"$set": {"ewb_id": ewb_data['id']}}
    )
    
    return EWBResponse(**ewb_data)

@api_router.get("/omc/ewb/{ewb_id}", response_model=EWBResponse)
async def get_ewb_api(ewb_id: str, user: dict = Depends(get_current_user)):
    """Get E-Way Bill"""
    ewb = await db.ewb_records.find_one({"id": ewb_id, "user_id": user['user_id']}, {"_id": 0})
    if not ewb:
        raise HTTPException(status_code=404, detail="EWB not found")
    return EWBResponse(**ewb)

# ==================== LR ENDPOINTS ====================

@api_router.post("/omc/lr", response_model=LRResponse)
async def create_lr_api(
    omc_id: str = Form(...),
    lr_number: str = Form(...),
    lr_date: str = Form(...),
    vehicle_number: str = Form(...),
    driver_name: str = Form(...),
    driver_mobile: str = Form(...),
    transport_mode: str = Form(...),
    transporter_name: str = Form(...),
    origin: str = Form(...),
    destination: str = Form(...),
    freight_amount: Optional[float] = Form(None),
    file: Optional[UploadFile] = File(None),
    user: dict = Depends(get_current_user)
):
    """Create Lorry Receipt with auto-extraction if file provided"""
    omc = await db.omc_records.find_one({"id": omc_id, "user_id": user['user_id']})
    if not omc:
        raise HTTPException(status_code=404, detail="OMC record not found")
    
    file_path = None
    if file:
        file_id = str(uuid.uuid4())
        file_ext = file.filename.split('.')[-1] if '.' in file.filename else 'pdf'
        file_path = UPLOADS_DIR / f"lr_{file_id}.{file_ext}"
        content = await file.read()
        with open(file_path, 'wb') as f:
            f.write(content)
    
    lr_data = {
        "id": str(uuid.uuid4()),
        "user_id": user['user_id'],
        "omc_id": omc_id,
        "lr_number": lr_number,
        "lr_date": lr_date,
        "vehicle_number": vehicle_number,
        "driver_name": driver_name,
        "driver_mobile": driver_mobile,
        "transport_mode": transport_mode,
        "transporter_name": transporter_name,
        "origin": origin,
        "destination": destination,
        "freight_amount": freight_amount,
        "file_path": str(file_path) if file_path else None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.lr_records.insert_one(lr_data)
    
    # Update OMC to LR_UPLOADED (from DISPATCHED)
    if omc['status'] == OMCStatus.DISPATCHED:
        await db.omc_records.update_one(
            {"id": omc_id},
            {
                "$set": {
                    "status": OMCStatus.LR_UPLOADED,
                    "lr_id": lr_data['id'],
                    "updated_at": datetime.now(timezone.utc).isoformat()
                },
                "$push": {
                    "status_timeline": {
                        "status": OMCStatus.LR_UPLOADED,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "notes": f"LR uploaded: {lr_number}"
                    }
                }
            }
        )
    
    return LRResponse(**lr_data)

@api_router.get("/omc/lr/{lr_id}", response_model=LRResponse)
async def get_lr_api(lr_id: str, user: dict = Depends(get_current_user)):
    """Get Lorry Receipt"""
    lr = await db.lr_records.find_one({"id": lr_id, "user_id": user['user_id']}, {"_id": 0})
    if not lr:
        raise HTTPException(status_code=404, detail="LR not found")
    return LRResponse(**lr)

# LR Extraction endpoint
@api_router.post("/omc/lr/extract")
async def extract_lr_from_file(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    """Extract LR details from uploaded file with plan limits"""
    
    # Get username for superuser check
    user_doc = await db.users.find_one({"user_id": user['user_id']}, {"_id": 0, "username": 1})
    username = user_doc.get("username") if user_doc else None
    
    # Check upload limit based on plan
    upload_check = await check_upload_limit(db, user['user_id'], username)
    
    if not upload_check["allowed"]:
        if upload_check.get("reason") == "upgrade_required":
            raise HTTPException(
                status_code=403,
                detail={
                    "message": upload_check["message"],
                    "plan_level": upload_check["plan_level"],
                    "upgrade_required": True
                }
            )
        else:
            raise HTTPException(
                status_code=429,
                detail={
                    "message": f"Daily upload limit ({upload_check['limit']}) reached. Please use manual entry or upgrade your plan.",
                    "limit": upload_check["limit"],
                    "used": upload_check.get("uploads_used", 0),
                    "plan_level": upload_check["plan_level"]
                }
            )
    
    allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'application/pdf']
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type")
    
    try:
        file_content = await file.read()
        file_type = 'pdf' if file.content_type == 'application/pdf' else 'image'
        
        # Use AI to extract LR data
        emergent_key = os.environ.get('EMERGENT_LLM_KEY')
        if not emergent_key:
            return {"extracted": False, "message": "AI extraction not available"}
        
        # Convert to base64
        if file_type == 'pdf':
            image_base64 = base64.b64encode(file_content).decode('utf-8')
        else:
            img = Image.open(io.BytesIO(file_content))
            if img.mode != 'RGB':
                img = img.convert('RGB')
            max_size = 2048
            if max(img.size) > max_size:
                ratio = max_size / max(img.size)
                new_size = tuple(int(dim * ratio) for dim in img.size)
                img = img.resize(new_size, Image.Resampling.LANCZOS)
            buffered = io.BytesIO()
            img.save(buffered, format="JPEG", quality=85)
            image_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')
        
        chat = LlmChat(
            api_key=emergent_key,
            session_id=str(uuid.uuid4()),
            system_message="""You are an expert LR (Lorry Receipt) data extractor for Indian logistics.
            Extract: lr_number, lr_date, vehicle_number, driver_name, driver_mobile, transport_mode (Road/Rail/Air), 
            transporter_name, origin, destination, freight_amount.
            Return ONLY valid JSON. If field not found, use null. Include confidence_score (0-1)."""
        ).with_model("openai", "gpt-5.2")
        
        image_content = ImageContent(image_base64=image_base64)
        user_message = UserMessage(
            text="Extract LR details from this document and return as JSON.",
            file_contents=[image_content]
        )
        
        response = await chat.send_message(user_message)
        
        # Increment upload count for plan tracking
        await increment_upload_count(db, user['user_id'])
        
        # Parse JSON response
        response_text = response.strip()
        if response_text.startswith('```'):
            response_text = response_text.split('\n', 1)[1].rsplit('\n', 1)[0].strip()
            if response_text.startswith('json'):
                response_text = response_text[4:].strip()
        
        data = json.loads(response_text)
        
        return {
            "extracted": True,
            "data": data,
            "confidence": data.get('confidence_score', 0.0)
        }
        
    except Exception as e:
        logger.error(f"Error extracting LR: {str(e)}")
        return {"extracted": False, "message": str(e)}
    if not lr:
        raise HTTPException(status_code=404, detail="LR not found")
    return LRResponse(**lr)

# ==================== OMC INVOICE ====================

@api_router.post("/omc/invoice")
async def create_invoice_from_omc_api(invoice: OMCInvoiceCreate, user: dict = Depends(get_current_user)):
    """Create Invoice from OMC"""
    omc = await db.omc_records.find_one({"id": invoice.omc_id, "user_id": user['user_id']})
    if not omc:
        raise HTTPException(status_code=404, detail="OMC record not found")
    
    if omc['status'] != OMCStatus.READY:
        raise HTTPException(status_code=400, detail="OMC must be in READY status to create invoice")
    
    # Create invoice using existing invoice system
    subtotal = sum(item['amount'] for item in invoice.items)
    gst_rate = 0.18
    
    if invoice.customer_gstin:
        igst = round(subtotal * gst_rate, 2)
        cgst = 0.0
        sgst = 0.0
    else:
        cgst = round(subtotal * (gst_rate / 2), 2)
        sgst = round(subtotal * (gst_rate / 2), 2)
        igst = 0.0
    
    total_gst = cgst + sgst + igst
    total_amount = subtotal + total_gst
    
    invoice_count = await db.invoices.count_documents({"user_id": user['user_id']})
    invoice_number = f"INV-{user['user_id'][:8].upper()}-{invoice_count + 1:04d}"
    
    # Auto-create or update customer
    customer_id = None
    if invoice.customer_name:
        # Check if customer exists by name
        existing_customer = await db.customers.find_one({
            "user_id": user['user_id'],
            "name": invoice.customer_name
        }, {"_id": 0})
        
        if existing_customer:
            customer_id = existing_customer['id']
            # Update total purchases
            await db.customers.update_one(
                {"id": customer_id},
                {"$inc": {"total_purchases": total_amount}}
            )
        else:
            # Create new customer
            customer_id = str(uuid.uuid4())
            new_customer = {
                "id": customer_id,
                "user_id": user['user_id'],
                "name": invoice.customer_name,
                "gstin": invoice.customer_gstin,
                "address": invoice.customer_address,
                "total_purchases": total_amount,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.customers.insert_one(new_customer)
            logger.info(f"Auto-created customer from OMC: {invoice.customer_name} (ID: {customer_id})")
    
    invoice_data = {
        "id": str(uuid.uuid4()),
        "user_id": user['user_id'],
        "omc_id": invoice.omc_id,
        "invoice_number": invoice_number,
        "invoice_date": datetime.now(timezone.utc).isoformat(),
        "customer_id": customer_id,
        "customer_name": invoice.customer_name,
        "customer_gstin": invoice.customer_gstin,
        "customer_address": invoice.customer_address,
        "items": invoice.items,
        "subtotal": subtotal,
        "cgst": cgst,
        "sgst": sgst,
        "igst": igst,
        "total_gst": total_gst,
        "total_amount": total_amount,
        "notes": invoice.notes,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    # INVENTORY MANAGEMENT: Deduct quantities from products (OMC Invoice)
    for item in invoice.items:
        # Try to find product by name
        product = await db.products.find_one({
            "user_id": user['user_id'],
            "name": item['product_name']
        }, {"_id": 0})
        
        if product:
            # Deduct quantity and increment total_ordered
            new_available = product.get('available_quantity', 0) - item['quantity']
            
            await db.products.update_one(
                {"id": product['id']},
                {
                    "$set": {"available_quantity": max(0, new_available)},
                    "$inc": {"total_ordered": item['quantity']}
                }
            )
            
            logger.info(f"[OMC] Product '{item['product_name']}': deducted {item['quantity']}, new available: {new_available}")
            
            # Check if stock is critical (<=10% of reorder level)
            reorder_level = product.get('reorder_level', 0)
            if reorder_level > 0 and new_available <= reorder_level * 0.1:
                logger.warning(f"[OMC] CRITICAL STOCK ALERT: {item['product_name']} - Available: {new_available}, Reorder: {reorder_level}")
                # Store alert in database
                alert = {
                    "id": str(uuid.uuid4()),
                    "user_id": user['user_id'],
                    "product_id": product['id'],
                    "product_name": product['name'],
                    "available_quantity": new_available,
                    "reorder_level": reorder_level,
                    "message": f"Your product {product['name']} has only {new_available} {product.get('unit', 'pcs')} left in stock. Please check and order accordingly.",
                    "severity": "critical",
                    "read": False,
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
                await db.inventory_alerts.insert_one(alert)
    
    await db.invoices.insert_one(invoice_data)
    logger.info(f"OMC Invoice created: {invoice_number} for customer: {invoice.customer_name}, Amount: ₹{total_amount}")
    
    # Update OMC
    await db.omc_records.update_one(
        {"id": invoice.omc_id},
        {
            "$set": {
                "status": OMCStatus.INVOICED,
                "invoice_id": invoice_data['id'],
                "total_amount": total_amount,
                "outstanding_amount": total_amount,
                "updated_at": datetime.now(timezone.utc).isoformat()
            },
            "$push": {
                "status_timeline": {
                    "status": OMCStatus.INVOICED,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "notes": f"Invoice created: {invoice_number}"
                }
            }
        }
    )
    
    return {"message": "Invoice created successfully", "invoice_id": invoice_data['id'], "invoice_number": invoice_number}

# ==================== PAYMENT RECORDING ====================

@api_router.post("/omc/payment")
async def record_payment_api(payment: PaymentRecordCreate, user: dict = Depends(get_current_user)):
    """Record payment for OMC"""
    omc = await db.omc_records.find_one({"id": payment.omc_id, "user_id": user['user_id']})
    if not omc:
        raise HTTPException(status_code=404, detail="OMC record not found")
    
    paid_amount = omc.get('paid_amount', 0.0) + payment.amount
    outstanding = omc['total_amount'] - paid_amount
    
    # Determine new status based on payment
    if outstanding <= 0:
        new_status = OMCStatus.PAID
    elif paid_amount > 0:
        # If any payment made but not fully paid, it's PARTIALLY_PAID
        # This applies after GRN_COMPLETED stage
        if omc['status'] in [OMCStatus.GRN_COMPLETED, OMCStatus.PARTIALLY_PAID, OMCStatus.INVOICED, OMCStatus.DISPATCHED, OMCStatus.LR_UPLOADED, OMCStatus.GOODS_RECEIVED]:
            new_status = OMCStatus.PARTIALLY_PAID
        else:
            new_status = omc['status']
    else:
        new_status = omc['status']
    
    # Record payment
    payment_record = {
        "id": str(uuid.uuid4()),
        "user_id": user['user_id'],
        "omc_id": payment.omc_id,
        "amount": payment.amount,
        "payment_date": payment.payment_date,
        "payment_method": payment.payment_method,
        "reference": payment.reference,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.payment_records.insert_one(payment_record)
    
    # Update OMC
    update_data = {
        "paid_amount": paid_amount,
        "outstanding_amount": max(0, outstanding),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    timeline_entry = {
        "status": new_status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "notes": f"Payment recorded: Rs. {payment.amount:,.2f}"
    }
    
    if new_status != omc['status']:
        update_data["status"] = new_status
        await db.omc_records.update_one(
            {"id": payment.omc_id},
            {
                "$set": update_data,
                "$push": {"status_timeline": timeline_entry}
            }
        )
    else:
        await db.omc_records.update_one(
            {"id": payment.omc_id},
            {"$set": update_data}
        )
    
    return {
        "message": "Payment recorded successfully",
        "paid_amount": paid_amount,
        "outstanding_amount": max(0, outstanding),
        "status": new_status
    }

# ==================== IVR PAYMENT REMINDERS ====================

@api_router.post("/omc/payment-reminder")
async def create_payment_reminder(reminder: PaymentReminderConfig, user: dict = Depends(get_current_user)):
    """Configure automated IVR payment reminders for Part Paid orders"""
    try:
        # Verify OMC exists and belongs to user
        omc = await db.omc_records.find_one({"id": reminder.omc_id, "user_id": user['user_id']})
        if not omc:
            raise HTTPException(status_code=404, detail="OMC record not found")
        
        # Verify OMC is in PARTIALLY_PAID status
        if omc['status'] != OMCStatus.PARTIALLY_PAID:
            raise HTTPException(status_code=400, detail="Reminders can only be set for Part Paid orders")
        
        # Get PO details for reminder
        po = await db.purchase_orders.find_one({"id": omc['po_id']})
        if not po:
            raise HTTPException(status_code=404, detail="PO not found")
        
        # Get invoice details for due date
        invoice = await db.invoices.find_one({"id": omc.get('invoice_id')})
        due_date = None
        if invoice:
            # Calculate due date based on payment terms (default 30 days if not specified)
            invoice_date = datetime.fromisoformat(invoice['invoice_date'])
            payment_terms_days = 30  # Default, should be extracted from PO or invoice
            due_date = (invoice_date + timedelta(days=payment_terms_days)).isoformat()
        
        # Check if reminder already exists
        existing = await db.payment_reminders.find_one({"omc_id": reminder.omc_id, "user_id": user['user_id']})
        if existing:
            # Update existing reminder
            await db.payment_reminders.update_one(
                {"id": existing['id']},
                {"$set": {
                    "calls_per_day": reminder.calls_per_day,
                    "start_date": reminder.start_date,
                    "end_date": reminder.end_date,
                    "enabled": reminder.enabled,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            return {"message": "Payment reminder updated successfully", "reminder_id": existing['id']}
        
        # Create new reminder
        reminder_data = {
            "id": str(uuid.uuid4()),
            "user_id": user['user_id'],
            "omc_id": reminder.omc_id,
            "po_number": po['po_number'],
            "pending_amount": omc.get('outstanding_amount', 0),
            "due_date": due_date or reminder.start_date,
            "calls_per_day": reminder.calls_per_day,
            "start_date": reminder.start_date,
            "end_date": reminder.end_date,
            "enabled": reminder.enabled,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.payment_reminders.insert_one(reminder_data)
        
        return {
            "message": "Payment reminder configured successfully",
            "reminder_id": reminder_data['id']
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating payment reminder: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/omc/payment-reminder/{omc_id}", response_model=PaymentReminderResponse)
async def get_payment_reminder(omc_id: str, user: dict = Depends(get_current_user)):
    """Get payment reminder configuration for an OMC"""
    reminder = await db.payment_reminders.find_one({"omc_id": omc_id, "user_id": user['user_id']}, {"_id": 0})
    if not reminder:
        raise HTTPException(status_code=404, detail="No reminder configured for this order")
    return PaymentReminderResponse(**reminder)

@api_router.delete("/omc/payment-reminder/{reminder_id}")
async def delete_payment_reminder(reminder_id: str, user: dict = Depends(get_current_user)):
    """Delete/disable payment reminder"""
    result = await db.payment_reminders.update_one(
        {"id": reminder_id, "user_id": user['user_id']},
        {"$set": {"enabled": False, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Reminder not found")
    return {"message": "Payment reminder disabled successfully"}

@api_router.post("/omc/payment-reminder/{reminder_id}/log-call")
async def log_reminder_call(reminder_id: str, call_status: str, duration: Optional[int] = None, notes: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Log a reminder call attempt (used by external IVR system)"""
    try:
        # Verify reminder exists
        reminder = await db.payment_reminders.find_one({"id": reminder_id, "user_id": user['user_id']})
        if not reminder:
            raise HTTPException(status_code=404, detail="Reminder not found")
        
        # Create call log entry
        call_log = {
            "id": str(uuid.uuid4()),
            "reminder_id": reminder_id,
            "omc_id": reminder['omc_id'],
            "call_timestamp": datetime.now(timezone.utc).isoformat(),
            "status": call_status,
            "duration": duration,
            "notes": notes,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.reminder_call_logs.insert_one(call_log)
        
        return {"message": "Call log recorded successfully", "log_id": call_log['id']}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error logging reminder call: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/omc/payment-reminder/{reminder_id}/call-logs")
async def get_reminder_call_logs(reminder_id: str, user: dict = Depends(get_current_user)):
    """Get call log history for a reminder"""
    try:
        # Verify reminder exists and belongs to user
        reminder = await db.payment_reminders.find_one({"id": reminder_id, "user_id": user['user_id']})
        if not reminder:
            raise HTTPException(status_code=404, detail="Reminder not found")
        
        logs = await db.reminder_call_logs.find({"reminder_id": reminder_id}, {"_id": 0})\
            .sort("call_timestamp", -1).to_list(100)
        
        return {"logs": logs}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching call logs: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== OMC SEARCH ====================

@api_router.get("/omc/search")
async def search_po_api(query: str, user: dict = Depends(get_current_user)):
    """Search PO by PO number"""
    try:
        # Search in purchase_orders
        po = await db.purchase_orders.find_one({
            "user_id": user['user_id'],
            "po_number": {"$regex": query, "$options": "i"}
        }, {"_id": 0})
        
        if not po:
            return {"found": False, "message": "No PO found"}
        
        # Get corresponding OMC
        omc = await db.omc_records.find_one({"po_id": po['id'], "user_id": user['user_id']}, {"_id": 0})
        
        if not omc:
            return {"found": False, "message": "OMC not found"}
        
        return {
            "found": True,
            "po": po,
            "omc": omc
        }
    except Exception as e:
        logger.error(f"Error searching PO: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== GRN (GOODS RECEIPT NOTE) ====================

@api_router.post("/omc/grn/upload")
async def upload_grn_with_ocr(
    file: UploadFile = File(...),
    omc_id: str = Form(...),
    user: dict = Depends(get_current_user)
):
    """Upload GRN PDF/Image and extract data using OCR with plan limits"""
    try:
        # Get username for superuser check
        user_doc = await db.users.find_one({"user_id": user['user_id']}, {"_id": 0, "username": 1})
        username = user_doc.get("username") if user_doc else None
        
        # Check upload limit based on plan
        upload_check = await check_upload_limit(db, user['user_id'], username)
        
        if not upload_check["allowed"]:
            if upload_check.get("reason") == "upgrade_required":
                raise HTTPException(
                    status_code=403,
                    detail={
                        "message": upload_check["message"],
                        "plan_level": upload_check["plan_level"],
                        "upgrade_required": True
                    }
                )
            else:
                raise HTTPException(
                    status_code=429,
                    detail={
                        "message": f"Daily upload limit ({upload_check['limit']}) reached. Please use manual entry or upgrade your plan.",
                        "limit": upload_check["limit"],
                        "used": upload_check.get("uploads_used", 0),
                        "plan_level": upload_check["plan_level"]
                    }
                )
        
        # Verify OMC exists and belongs to user
        omc = await db.omc_records.find_one({"id": omc_id, "user_id": user['user_id']})
        if not omc:
            raise HTTPException(status_code=404, detail="OMC record not found")
        
        if omc['status'] != OMCStatus.GOODS_RECEIVED:
            raise HTTPException(status_code=400, detail="OMC must be in GOODS_RECEIVED status to upload GRN")
        
        # Validate file type
        allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'application/pdf']
        if file.content_type not in allowed_types:
            raise HTTPException(status_code=400, detail="Invalid file type. Only JPG, PNG, and PDF allowed.")
        
        # Read and save file
        file_content = await file.read()
        file_type = 'pdf' if file.content_type == 'application/pdf' else 'image'
        
        file_id = str(uuid.uuid4())
        file_ext = file.filename.split('.')[-1] if '.' in file.filename else 'pdf'
        file_path = UPLOADS_DIR / f"grn_{file_id}.{file_ext}"
        with open(file_path, 'wb') as f:
            f.write(file_content)
        
        # Extract GRN data using OCR
        extracted_data = await extract_grn_from_document(file_content, file_type)
        
        # Increment upload count for plan tracking
        await increment_upload_count(db, user['user_id'])
        
        return {
            "message": "GRN file uploaded and processed",
            "file_path": str(file_path),
            "extracted_data": extracted_data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading GRN: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/omc/grn")
async def create_grn_api(grn: GRNCreate, user: dict = Depends(get_current_user)):
    """Create GRN (Goods Receipt Note) with full details and update OMC status"""
    try:
        # Verify OMC exists and belongs to user
        omc = await db.omc_records.find_one({"id": grn.omc_id, "user_id": user['user_id']})
        if not omc:
            raise HTTPException(status_code=404, detail="OMC record not found")
        
        if omc['status'] != OMCStatus.GOODS_RECEIVED:
            raise HTTPException(status_code=400, detail="OMC must be in GOODS_RECEIVED status to create GRN")
        
        # Create GRN record with all fields
        grn_data = {
            "id": str(uuid.uuid4()),
            "user_id": user['user_id'],
            "omc_id": grn.omc_id,
            "grn_number": grn.grn_number,
            "grn_date": grn.grn_date,
            "supplier_name": grn.supplier_name,
            "po_number": grn.po_number,
            "invoice_number": grn.invoice_number,
            "item_code": grn.item_code,
            "item_description": grn.item_description,
            "hsn_code": grn.hsn_code,
            "uom": grn.uom,
            "ordered_qty": grn.ordered_qty,
            "received_qty": grn.received_qty,
            "accepted_qty": grn.accepted_qty,
            "rejected_qty": grn.rejected_qty,
            "rate": grn.rate,
            "item_value": grn.item_value,
            "taxable_value": grn.taxable_value,
            "gst_rate": grn.gst_rate,
            "cgst_amount": grn.cgst_amount,
            "sgst_amount": grn.sgst_amount,
            "igst_amount": grn.igst_amount,
            "stock_type": grn.stock_type,
            "posting_date": grn.posting_date,
            "financial_period": grn.financial_period,
            "remarks": grn.remarks,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.grn_records.insert_one(grn_data)
        
        # Update OMC status to GRN_COMPLETED
        await db.omc_records.update_one(
            {"id": grn.omc_id},
            {
                "$set": {
                    "status": OMCStatus.GRN_COMPLETED,
                    "grn_id": grn_data['id'],
                    "updated_at": datetime.now(timezone.utc).isoformat()
                },
                "$push": {
                    "status_timeline": {
                        "status": OMCStatus.GRN_COMPLETED,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "notes": f"GRN completed: {grn.grn_number}"
                    }
                }
            }
        )
        
        return {
            "message": "GRN created successfully",
            "grn_id": grn_data['id'],
            "grn_number": grn.grn_number
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating GRN: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))



@api_router.post("/omc/{omc_id}/skip-grn")
async def skip_grn(omc_id: str, user: dict = Depends(get_current_user)):
    """Skip GRN step and move directly to payment stage"""
    try:
        from omc_module import OMCStatus
        
        # Verify OMC exists and belongs to user
        omc = await db.omc_records.find_one({"id": omc_id, "user_id": user['user_id']})
        if not omc:
            raise HTTPException(status_code=404, detail="OMC record not found")
        
        # Can skip GRN from LR_UPLOADED or GOODS_RECEIVED status
        if omc['status'] not in [OMCStatus.LR_UPLOADED, OMCStatus.GOODS_RECEIVED]:
            raise HTTPException(
                status_code=400, 
                detail="Can only skip GRN from LR_UPLOADED or GOODS_RECEIVED status"
            )
        
        # Update OMC status directly to GRN_COMPLETED with skip note
        await db.omc_records.update_one(
            {"id": omc_id},
            {
                "$set": {
                    "status": OMCStatus.GRN_COMPLETED,
                    "grn_skipped": True,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                },
                "$push": {
                    "status_timeline": {
                        "status": OMCStatus.GRN_COMPLETED,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "notes": "GRN step skipped - moved directly to payment stage"
                    }
                }
            }
        )
        
        logger.info(f"GRN skipped for OMC: {omc_id}")
        
        return {
            "message": "GRN step skipped successfully",
            "omc_id": omc_id,
            "new_status": OMCStatus.GRN_COMPLETED
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error skipping GRN: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/omc/grn/{grn_id}")
async def get_grn_api(grn_id: str, user: dict = Depends(get_current_user)):
    """Get GRN details"""
    grn = await db.grn_records.find_one({"id": grn_id, "user_id": user['user_id']}, {"_id": 0})
    if not grn:
        raise HTTPException(status_code=404, detail="GRN not found")
    return grn

# ==================== OMC PDF GENERATION ====================

@api_router.get("/omc/pdf/{omc_id}")
async def generate_omc_pdf_api(omc_id: str, user: dict = Depends(get_current_user)):
    """Generate comprehensive OMC PDF with all details"""
    try:
        # Rupee symbol for HTML
        rs = "Rs."  # Using Rs. instead of symbol to avoid encoding issues
        
        # Get OMC record
        omc = await db.omc_records.find_one({"id": omc_id, "user_id": user['user_id']}, {"_id": 0})
        if not omc:
            raise HTTPException(status_code=404, detail="OMC record not found")
        
        # Get PO details
        po = await db.purchase_orders.find_one({"id": omc['po_id']}, {"_id": 0})
        if not po:
            raise HTTPException(status_code=404, detail="PO not found")
        
        # Get user/business details
        user_doc = await db.users.find_one({"user_id": user['user_id']}, {"_id": 0})
        
        # Get invoice if exists
        invoice = None
        if omc.get('invoice_id'):
            invoice = await db.invoices.find_one({"id": omc['invoice_id']}, {"_id": 0})
        
        # Get E-Way Bill if exists
        ewb = None
        if omc.get('ewb_id'):
            ewb = await db.ewb_records.find_one({"id": omc['ewb_id']}, {"_id": 0})
        
        # Get LR if exists
        lr = None
        if omc.get('lr_id'):
            lr = await db.lr_records.find_one({"id": omc['lr_id']}, {"_id": 0})
        
        # Get GRN if exists
        grn = None
        if omc.get('grn_id'):
            grn = await db.grn_records.find_one({"id": omc['grn_id']}, {"_id": 0})
        
        # Get payment records
        payments = await db.payment_records.find({"omc_id": omc_id}, {"_id": 0}).to_list(100)
        
        # Build payment rows HTML
        payment_rows_html = ""
        for payment in payments:
            payment_rows_html += f"""
                <tr>
                    <td>{payment['payment_date']}</td>
                    <td>Rs. {payment['amount']:,.2f}</td>
                    <td>{payment.get('payment_method', 'N/A')}</td>
                    <td>{payment.get('reference', 'N/A')}</td>
                </tr>
"""
        
        # Build PO items HTML
        po_items_html = ""
        for idx, item in enumerate(po['items']):
            po_items_html += f"""
                <tr>
                    <td>{idx + 1}</td>
                    <td>{item['item_name']}</td>
                    <td>{item['quantity']}</td>
                    <td>{item['unit']}</td>
                    <td>Rs. {item['rate']:,.2f}</td>
                    <td>Rs. {item['amount']:,.2f}</td>
                </tr>
"""
        
        # Build status timeline HTML
        timeline_html = ""
        for entry in omc.get('status_timeline', []):
            entry_time = datetime.fromisoformat(entry['timestamp']).strftime('%d-%b-%Y %H:%M')
            timeline_html += f"""
                <tr>
                    <td>{entry['status'].replace('_', ' ')}</td>
                    <td>{entry_time}</td>
                    <td>{entry.get('notes', '')}</td>
                </tr>
"""
        
        # Generate HTML PDF content
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>OMC Report - {po['po_number']}</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 40px;
            color: #333;
        }}
        h1 {{
            color: #0F766E;
            border-bottom: 3px solid #0F766E;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #0F766E;
            margin-top: 30px;
            border-bottom: 2px solid #D1D5DB;
            padding-bottom: 5px;
        }}
        .header {{
            text-align: center;
            margin-bottom: 30px;
        }}
        .section {{
            margin-bottom: 25px;
            page-break-inside: avoid;
        }}
        .info-grid {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
            margin-bottom: 15px;
        }}
        .info-item {{
            padding: 10px;
            background-color: #F9FAFB;
            border-left: 3px solid #0F766E;
        }}
        .info-label {{
            font-weight: bold;
            color: #6B7280;
            font-size: 12px;
            text-transform: uppercase;
        }}
        .info-value {{
            font-size: 14px;
            color: #111827;
            margin-top: 4px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 15px 0;
        }}
        th, td {{
            border: 1px solid #D1D5DB;
            padding: 10px;
            text-align: left;
        }}
        th {{
            background-color: #0F766E;
            color: white;
            font-weight: bold;
        }}
        .status-badge {{
            display: inline-block;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: bold;
            background-color: #10B981;
            color: white;
        }}
        .total-row {{
            background-color: #F3F4F6;
            font-weight: bold;
        }}
        .footer {{
            margin-top: 40px;
            text-align: center;
            font-size: 12px;
            color: #6B7280;
            border-top: 1px solid #D1D5DB;
            padding-top: 20px;
        }}
        @media print {{
            body {{ margin: 20px; }}
            .section {{ page-break-inside: avoid; }}
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>ORDER MANAGEMENT CYCLE REPORT</h1>
        <p><strong>PO Number:</strong> {po['po_number']}</p>
        <p><strong>Generated:</strong> {datetime.now(timezone.utc).strftime('%d-%b-%Y %H:%M')} UTC</p>
        <div class="status-badge">{omc['status'].replace('_', ' ')}</div>
    </div>

    <!-- Business Details -->
    <div class="section">
        <h2>Business Details</h2>
        <div class="info-grid">
            <div class="info-item">
                <div class="info-label">Business Name</div>
                <div class="info-value">{user_doc.get('business_name', 'N/A')}</div>
            </div>
            <div class="info-item">
                <div class="info-label">GSTIN</div>
                <div class="info-value">{user_doc.get('business_gstin', 'N/A')}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Address</div>
                <div class="info-value">{user_doc.get('business_address', 'N/A')}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Contact</div>
                <div class="info-value">{user_doc.get('business_phone', 'N/A')}</div>
            </div>
        </div>
    </div>

    <!-- Purchase Order Details -->
    <div class="section">
        <h2>Purchase Order Details</h2>
        <div class="info-grid">
            <div class="info-item">
                <div class="info-label">PO Number</div>
                <div class="info-value">{po['po_number']}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Buyer Name</div>
                <div class="info-value">{po['buyer_name']}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Expected Dispatch</div>
                <div class="info-value">{po['expected_dispatch_date']}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Payment Terms</div>
                <div class="info-value">{po.get('payment_terms', 'N/A')}</div>
            </div>
        </div>
        
        <h3>Items</h3>
        <table>
            <thead>
                <tr>
                    <th>#</th>
                    <th>Item Name</th>
                    <th>Quantity</th>
                    <th>Unit</th>
                    <th>Rate ({rs})</th>
                    <th>Amount ({rs})</th>
                </tr>
            </thead>
            <tbody>
                {po_items_html}
                <tr class="total-row">
                    <td colspan="5" style="text-align: right;">Total</td>
                    <td>Rs. {po['total_amount']:,.2f}</td>
                </tr>
            </tbody>
        </table>
    </div>

    <!-- Invoice Details -->
    {f'''
    <div class="section">
        <h2>Invoice Details</h2>
        <div class="info-grid">
            <div class="info-item">
                <div class="info-label">Invoice Number</div>
                <div class="info-value">{invoice['invoice_number']}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Invoice Date</div>
                <div class="info-value">{invoice['invoice_date'][:10]}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Customer GSTIN</div>
                <div class="info-value">{invoice.get('customer_gstin', 'N/A')}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Total Amount</div>
                <div class="info-value">Rs. {invoice['total_amount']:,.2f}</div>
            </div>
        </div>
        
        <table>
            <thead>
                <tr>
                    <th>Description</th>
                    <th>Amount ({rs})</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td>Subtotal</td>
                    <td>Rs. {invoice['subtotal']:,.2f}</td>
                </tr>
                <tr>
                    <td>CGST</td>
                    <td>Rs. {invoice['cgst']:,.2f}</td>
                </tr>
                <tr>
                    <td>SGST</td>
                    <td>Rs. {invoice['sgst']:,.2f}</td>
                </tr>
                <tr>
                    <td>IGST</td>
                    <td>Rs. {invoice['igst']:,.2f}</td>
                </tr>
                <tr class="total-row">
                    <td>Total Amount</td>
                    <td>Rs. {invoice['total_amount']:,.2f}</td>
                </tr>
            </tbody>
        </table>
    </div>
    ''' if invoice else ''}

    <!-- E-Way Bill -->
    {f'''
    <div class="section">
        <h2>E-Way Bill</h2>
        <div class="info-item">
            <div class="info-label">E-Way Bill Number</div>
            <div class="info-value">{ewb['ewb_number']}</div>
        </div>
    </div>
    ''' if ewb else ''}

    <!-- Dispatch & LR Details -->
    {f'''
    <div class="section">
        <h2>Dispatch & Lorry Receipt Details</h2>
        <div class="info-grid">
            <div class="info-item">
                <div class="info-label">LR Number</div>
                <div class="info-value">{lr['lr_number']}</div>
            </div>
            <div class="info-item">
                <div class="info-label">LR Date</div>
                <div class="info-value">{lr['lr_date']}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Vehicle Number</div>
                <div class="info-value">{lr['vehicle_number']}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Driver Name</div>
                <div class="info-value">{lr['driver_name']}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Driver Mobile</div>
                <div class="info-value">{lr['driver_mobile']}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Transporter</div>
                <div class="info-value">{lr['transporter_name']}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Transport Mode</div>
                <div class="info-value">{lr['transport_mode']}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Freight Amount</div>
                <div class="info-value">Rs. {lr.get('freight_amount', 0):,.2f}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Origin</div>
                <div class="info-value">{lr['origin']}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Destination</div>
                <div class="info-value">{lr['destination']}</div>
            </div>
        </div>
    </div>
    ''' if lr else ''}

    <!-- GRN Details -->
    {f'''
    <div class="section">
        <h2>GRN (Goods Receipt Note) Details</h2>
        <div class="info-grid">
            <div class="info-item">
                <div class="info-label">GRN Number</div>
                <div class="info-value">{grn['grn_number']}</div>
            </div>
            <div class="info-item">
                <div class="info-label">GRN Date</div>
                <div class="info-value">{grn['grn_date']}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Quantity Received</div>
                <div class="info-value">{grn['quantity_received']}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Short Quantity</div>
                <div class="info-value">{grn.get('short_quantity', 0)}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Excess Quantity</div>
                <div class="info-value">{grn.get('excess_quantity', 0)}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Remarks</div>
                <div class="info-value">{grn.get('remarks', 'None')}</div>
            </div>
        </div>
    </div>
    ''' if grn else ''}

    <!-- Payment Details -->
    <div class="section">
        <h2>Payment Details</h2>
        <div class="info-grid">
            <div class="info-item">
                <div class="info-label">Total Amount</div>
                <div class="info-value">Rs. {omc['total_amount']:,.2f}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Paid Amount</div>
                <div class="info-value">Rs. {omc.get('paid_amount', 0):,.2f}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Outstanding Amount</div>
                <div class="info-value">Rs. {omc.get('outstanding_amount', 0):,.2f}</div>
            </div>
            <div class="info-item">
                <div class="info-label">Payment Status</div>
                <div class="info-value">{omc['status'].replace('_', ' ')}</div>
            </div>
        </div>
        
        {f'''
        <h3>Payment History</h3>
        <table>
            <thead>
                <tr>
                    <th>Date</th>
                    <th>Amount ({rs})</th>
                    <th>Method</th>
                    <th>Reference</th>
                </tr>
            </thead>
            <tbody>
                {payment_rows_html}
            </tbody>
        </table>
        ''' if payments else '<p>No payments recorded yet.</p>'}
    </div>

    <!-- Status Timeline -->
    <div class="section">
        <h2>Status Timeline</h2>
        <table>
            <thead>
                <tr>
                    <th>Status</th>
                    <th>Timestamp</th>
                    <th>Notes</th>
                </tr>
            </thead>
            <tbody>
                {timeline_html}
            </tbody>
        </table>
    </div>

    <div class="footer">
        <p>This is a computer-generated document. No signature required.</p>
        <p>Generated by {user_doc.get('business_name', 'Bizupy OMC')}</p>
        <p>Report Date: {datetime.now(timezone.utc).strftime('%d %B %Y, %H:%M UTC')}</p>
    </div>
</body>
</html>
"""
        
        return {
            "html": html_content,
            "po_number": po['po_number'],
            "omc_status": omc['status']
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating PDF: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate PDF: {str(e)}")

# ==================== DASHBOARD MONTHLY OVERVIEW ====================

@api_router.get("/dashboard/monthly-overview")
async def get_monthly_overview(user: dict = Depends(get_current_user)):
    """Get monthly PO overview for dashboard"""
    try:
        # Get current month range
        now = datetime.now(timezone.utc)
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat()
        
        # Count POs created this month (regardless of status)
        pos_this_month = await db.purchase_orders.count_documents({
            "user_id": user['user_id'],
            "created_at": {"$gte": month_start}
        })
        
        # Get total value of POs this month
        pos = await db.purchase_orders.find({
            "user_id": user['user_id'],
            "created_at": {"$gte": month_start}
        }, {"_id": 0, "total_amount": 1}).to_list(1000)
        
        total_value = sum(po.get('total_amount', 0) for po in pos)
        
        # Get OMC status breakdown for this month
        omcs = await db.omc_records.find({
            "user_id": user['user_id'],
            "created_at": {"$gte": month_start}
        }, {"_id": 0}).to_list(1000)
        
        status_counts = {}
        for status in OMCStatus.all():
            count = sum(1 for omc in omcs if omc.get('status') == status)
            status_counts[status] = count
        
        return {
            "pos_this_month": pos_this_month,
            "total_value": total_value,
            "status_counts": status_counts
        }
        
    except Exception as e:
        logger.error(f"Error getting monthly overview: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== OMC DASHBOARD STATS ====================

@api_router.get("/omc/stats")
async def get_omc_stats_api(user: dict = Depends(get_current_user)):
    """Get OMC dashboard statistics"""
    total_omcs = await db.omc_records.count_documents({"user_id": user['user_id']})
    
    # Count by status
    status_counts = {}
    for status_value in OMCStatus.all():
        count = await db.omc_records.count_documents({"user_id": user['user_id'], "status": status_value})
        status_counts[status_value] = count
    
    # Total outstanding
    omcs = await db.omc_records.find({"user_id": user['user_id']}, {"_id": 0}).to_list(1000)
    total_outstanding = sum(omc.get('outstanding_amount', 0) for omc in omcs)
    total_value = sum(omc.get('total_amount', 0) for omc in omcs)
    
    # Overdue POs
    today = datetime.now(timezone.utc).isoformat()[:10]
    overdue_count = 0
    for omc in omcs:
        if omc['status'] == OMCStatus.PO_CAPTURED:
            po = await db.purchase_orders.find_one({"id": omc['po_id']})
            if po and po.get('expected_dispatch_date', '9999') < today:
                overdue_count += 1
    
    return {
        "total_omcs": total_omcs,
        "status_counts": status_counts,
        "total_outstanding": total_outstanding,
        "total_value": total_value,
        "overdue_pos": overdue_count
    }


# ==================== BIZBOT AI ASSISTANT ====================
from bizbot_module import BizBot
from subscription_module import (
    get_user_subscription,
    check_upload_limit,
    increment_upload_count,
    get_plan_features,
    upgrade_user_plan,
    check_feature_access,
    get_all_plans,
    PlanLevel,
    is_superuser
)

# ==================== SUBSCRIPTION & PLANS ====================

@api_router.get("/subscription/plans")
async def get_plans_api():
    """Get all available subscription plans"""
    plans = await get_all_plans()
    return {"plans": plans}

@api_router.get("/subscription/my-plan")
async def get_my_plan_api(user: dict = Depends(get_current_user)):
    """Get current user's subscription and features"""
    # Get username for superuser check
    user_doc = await db.users.find_one({"user_id": user['user_id']}, {"_id": 0, "username": 1})
    username = user_doc.get("username") if user_doc else None
    
    features = await get_plan_features(db, user['user_id'], username)
    return features

@api_router.post("/subscription/check-upload")
async def check_upload_limit_api(user: dict = Depends(get_current_user)):
    """Check if user can upload (within daily limit)"""
    # Get username for superuser check
    user_doc = await db.users.find_one({"user_id": user['user_id']}, {"_id": 0, "username": 1})
    username = user_doc.get("username") if user_doc else None
    
    check = await check_upload_limit(db, user['user_id'], username)
    return check

@api_router.post("/subscription/upgrade")
async def upgrade_plan_api(
    plan_level: int = Form(...),
    payment_id: str = Form(None),
    user: dict = Depends(get_current_user)
):
    """Upgrade user plan after successful payment"""
    result = await upgrade_user_plan(db, user['user_id'], plan_level, payment_id)
    return result

@api_router.post("/subscription/verify-payment")
async def verify_razorpay_payment_api(
    razorpay_payment_id: str = Form(...),
    razorpay_order_id: str = Form(...),
    razorpay_signature: str = Form(...),
    plan_level: int = Form(...),
    user: dict = Depends(get_current_user)
):
    """Verify Razorpay payment and activate subscription"""
    import razorpay
    import hmac
    import hashlib
    
    razorpay_key = os.getenv('RAZORPAY_KEY_ID')
    razorpay_secret = os.getenv('RAZORPAY_KEY_SECRET')
    
    if not razorpay_key or not razorpay_secret:
        raise HTTPException(status_code=500, detail="Payment gateway not configured")
    
    try:
        # Verify signature
        generated_signature = hmac.new(
            razorpay_secret.encode(),
            f"{razorpay_order_id}|{razorpay_payment_id}".encode(),
            hashlib.sha256
        ).hexdigest()
        
        if generated_signature != razorpay_signature:
            raise HTTPException(status_code=400, detail="Payment verification failed")
        
        # Payment verified, upgrade user
        result = await upgrade_user_plan(db, user['user_id'], plan_level, razorpay_payment_id)
        
        return {
            "success": True,
            "message": "Payment verified and plan upgraded successfully",
            **result
        }
    except Exception as e:
        logger.error(f"Payment verification error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

@api_router.post("/subscription/create-order")
async def create_razorpay_order_api(
    plan_level: int = Form(...),
    user: dict = Depends(get_current_user)
):
    """Create Razorpay order for subscription payment"""
    import razorpay
    from subscription_module import PLAN_CONFIGS
    
    razorpay_key = os.getenv('RAZORPAY_KEY_ID')
    razorpay_secret = os.getenv('RAZORPAY_KEY_SECRET')
    
    if not razorpay_key or not razorpay_secret:
        raise HTTPException(status_code=500, detail="Payment gateway not configured")
    
    if plan_level not in PLAN_CONFIGS:
        raise HTTPException(status_code=400, detail="Invalid plan level")
    
    plan_config = PLAN_CONFIGS[plan_level]
    amount = plan_config["price"] * 100  # Convert to paise
    
    if amount == 0:
        raise HTTPException(status_code=400, detail="Cannot create order for free plan")
    
    try:
        client = razorpay.Client(auth=(razorpay_key, razorpay_secret))
        
        order = client.order.create({
            "amount": amount,
            "currency": "INR",
            "payment_capture": 1,
            "notes": {
                "user_id": user['user_id'],
                "plan_level": plan_level,
                "plan_name": plan_config["name"]
            }
        })
        
        return {
            "order_id": order["id"],
            "amount": amount,
            "currency": "INR",
            "razorpay_key": razorpay_key,
            "plan_name": plan_config["name"]
        }
    except Exception as e:
        logger.error(f"Order creation error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/bizbot/chat")
async def bizbot_chat_api(
    message: str = Form(...),
    files: List[UploadFile] = File(default=[]),
    user: dict = Depends(get_current_user)
):
    """
    Chat with BizBot AI Assistant
    Supports text messages and image uploads
    Only available for Business plan users
    """
    try:
        # Check BizBot access - only Business plan and superusers
        from subscription_module import get_plan_features
        
        user_doc = await db.users.find_one({"user_id": user['user_id']}, {"_id": 0, "username": 1})
        username = user_doc.get("username") if user_doc else None
        
        features = await get_plan_features(db, user['user_id'], username)
        
        if not features.get("features", {}).get("bizbot_access", False):
            raise HTTPException(
                status_code=403,
                detail={
                    "message": "BizBot AI is available only for Business plan users. Please upgrade to access this feature.",
                    "plan_level": features.get("plan_level", 0),
                    "feature": "bizbot_access",
                    "upgrade_required": True
                }
            )
        
        # Process uploaded images
        images = []
        for file in files:
            content = await file.read()
            base64_image = base64.b64encode(content).decode('utf-8')
            images.append(base64_image)
        
        # Initialize BizBot
        bizbot = BizBot(user['user_id'], db)
        
        # Get AI response
        result = await bizbot.chat(message, images if images else None)
        
        # Save chat history
        chat_record = {
            "id": f"chat_{uuid.uuid4().hex[:12]}",
            "user_id": user['user_id'],
            "message": message,
            "has_images": len(images) > 0,
            "image_count": len(images),
            "response": result.get('response'),
            "actions_taken": result.get('actions_taken', []),
            "success": result.get('success', False),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        await db.bizbot_chats.insert_one(chat_record)
        
        return result
        
    except Exception as e:
        logger.error(f"BizBot chat error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/bizbot/history")
async def get_bizbot_history_api(
    limit: int = 50,
    user: dict = Depends(get_current_user)
):
    """Get chat history with BizBot"""
    try:
        chats = []
        async for chat in db.bizbot_chats.find(
            {"user_id": user['user_id']},
            {"_id": 0}
        ).sort("timestamp", -1).limit(limit):
            chats.append(chat)
        
        return {"chats": chats, "count": len(chats)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.delete("/bizbot/history")
async def clear_bizbot_history_api(user: dict = Depends(get_current_user)):
    """Clear chat history"""
    try:
        result = await db.bizbot_chats.delete_many({"user_id": user['user_id']})
        return {"message": f"Deleted {result.deleted_count} chat messages"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Include router
app.include_router(api_router)

# Serve uploaded files
@app.get("/uploads/{filename}")
async def get_upload(filename: str):
    """Serve uploaded files"""
    file_path = UPLOADS_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path)

# Custom CORS middleware to allow all origins with credentials
@app.middleware("http")
async def custom_cors_middleware(request: Request, call_next):
    origin = request.headers.get("origin")
    
    response = await call_next(request)
    
    # Allow any origin (dynamic reflection)
    if origin:
        response.headers["Access-Control-Allow-Origin"] = origin
    else:
        response.headers["Access-Control-Allow-Origin"] = "*"
    
    response.headers["Access-Control-Allow-Credentials"] = "true"
    response.headers["Access-Control-Allow-Methods"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "*"
    
    return response

# Handle preflight requests
@app.options("/{path:path}")
async def options_handler(request: Request, path: str):
    origin = request.headers.get("origin", "*")
    return JSONResponse(
        content={},
        headers={
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Credentials": "true",
            "Access-Control-Allow-Methods": "*",
            "Access-Control-Allow-Headers": "*",
        }
    )

# Comment out the old CORS middleware
# app.add_middleware(
#     CORSMiddleware,
#     allow_credentials=True,
#     allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()