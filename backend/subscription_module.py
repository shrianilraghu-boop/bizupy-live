"""
Subscription and Plan Management Module
Handles user plan levels and feature access
"""

from datetime import datetime, timezone, timedelta
from typing import Dict, Optional, List
from enum import IntEnum

class PlanLevel(IntEnum):
    """Plan levels for subscription tiers"""
    STANDARD = 0  # Free plan - Manual entry only
    PRO = 1       # Pro plan - 15 uploads/day
    BUSINESS = 2  # Business plan - 50 uploads/day + BizBot

# Superuser accounts with unlimited access
SUPERUSERS = ["vikesh106", "vikesh105", "vikesh104"]

def is_superuser(username: str) -> bool:
    """Check if user is a superuser"""
    return username.lower() in [su.lower() for su in SUPERUSERS]

# Plan configurations
PLAN_CONFIGS = {
    PlanLevel.STANDARD: {
        "name": "Standard Plan",
        "level": 0,
        "price": 0,
        "daily_upload_limit": 0,
        "features": {
            "bill_upload": False,
            "po_upload": False,
            "lr_upload": False,
            "grn_upload": False,
            "ocr_extraction": False,
            "bizbot_access": False,
            "manual_entry": True,
            "invoice_generation": True,
            "ledger_access": True,
            "customer_management": True,
            "product_management": True
        },
        "description": "Basic plan with manual data entry"
    },
    PlanLevel.PRO: {
        "name": "Pro Plan",
        "level": 1,
        "price": 999,  # ₹999/month
        "daily_upload_limit": 15,
        "features": {
            "bill_upload": True,
            "po_upload": True,
            "lr_upload": True,
            "grn_upload": True,
            "ocr_extraction": True,
            "bizbot_access": False,
            "manual_entry": True,
            "invoice_generation": True,
            "ledger_access": True,
            "customer_management": True,
            "product_management": True,
            "advanced_analytics": True
        },
        "description": "AI-powered features with 15 uploads/day"
    },
    PlanLevel.BUSINESS: {
        "name": "Business Plan",
        "level": 2,
        "price": 2499,  # ₹2499/month
        "daily_upload_limit": 50,
        "features": {
            "bill_upload": True,
            "po_upload": True,
            "lr_upload": True,
            "grn_upload": True,
            "ocr_extraction": True,
            "bizbot_access": True,
            "manual_entry": True,
            "invoice_generation": True,
            "ledger_access": True,
            "customer_management": True,
            "product_management": True,
            "advanced_analytics": True,
            "priority_support": True,
            "custom_branding": True
        },
        "description": "Complete automation with BizBot AI and 50 uploads/day"
    }
}


async def get_user_subscription(db, user_id: str, username: str = None) -> Dict:
    """Get user's current subscription details"""
    
    # Check if superuser - unlimited access
    if username and is_superuser(username):
        return {
            "user_id": user_id,
            "plan_level": PlanLevel.BUSINESS,  # Highest level
            "plan_name": "Superuser (Unlimited)",
            "status": "active",
            "is_superuser": True,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": None,  # Never expires
            "daily_uploads_used": 0,
            "last_upload_date": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    
    subscription = await db.user_subscriptions.find_one(
        {"user_id": user_id},
        {"_id": 0}
    )
    
    if not subscription:
        # Check users collection for plan_level
        user = await db.users.find_one({"user_id": user_id}, {"_id": 0, "plan_level": 1})
        plan_level = user.get("plan_level", PlanLevel.STANDARD) if user else PlanLevel.STANDARD
        
        # Create subscription based on user's plan
        subscription = {
            "user_id": user_id,
            "plan_level": plan_level,
            "plan_name": PLAN_CONFIGS[plan_level]["name"],
            "status": "active",
            "is_superuser": False,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": None if plan_level == PlanLevel.STANDARD else (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
            "daily_uploads_used": 0,
            "last_upload_date": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.user_subscriptions.insert_one(subscription)
    
    # Add superuser flag
    subscription["is_superuser"] = False
    
    return subscription


async def check_upload_limit(db, user_id: str, username: str = None) -> Dict:
    """
    Check if user has reached daily upload limit
    Superusers have unlimited uploads
    Returns: {
        "allowed": bool,
        "remaining": int,
        "limit": int,
        "plan_level": int,
        "plan_name": str
    }
    """
    # Superusers bypass all limits
    if username and is_superuser(username):
        return {
            "allowed": True,
            "remaining": 999999,
            "limit": 999999,
            "plan_level": PlanLevel.BUSINESS,
            "plan_name": "Superuser (Unlimited)",
            "is_superuser": True
        }
    
    subscription = await get_user_subscription(db, user_id, username)
    
    plan_level = subscription.get("plan_level", PlanLevel.STANDARD)
    plan_config = PLAN_CONFIGS.get(plan_level, PLAN_CONFIGS[PlanLevel.STANDARD])
    
    daily_limit = plan_config["daily_upload_limit"]
    
    # Standard plan has no upload feature
    if plan_level == PlanLevel.STANDARD:
        return {
            "allowed": False,
            "remaining": 0,
            "limit": 0,
            "plan_level": plan_level,
            "plan_name": plan_config["name"],
            "reason": "upgrade_required",
            "message": "Upload feature not available on Standard plan. Please upgrade to Pro or Business plan."
        }
    
    # Check if we need to reset daily counter
    today = datetime.now(timezone.utc).date().isoformat()
    last_upload_date = subscription.get("last_upload_date")
    
    if last_upload_date != today:
        # Reset counter for new day
        await db.user_subscriptions.update_one(
            {"user_id": user_id},
            {
                "$set": {
                    "daily_uploads_used": 0,
                    "last_upload_date": today
                }
            }
        )
        subscription["daily_uploads_used"] = 0
    
    uploads_used = subscription.get("daily_uploads_used", 0)
    remaining = max(0, daily_limit - uploads_used)
    
    return {
        "allowed": uploads_used < daily_limit,
        "remaining": remaining,
        "limit": daily_limit,
        "plan_level": plan_level,
        "plan_name": plan_config["name"],
        "uploads_used": uploads_used,
        "is_superuser": False
    }


async def increment_upload_count(db, user_id: str) -> bool:
    """Increment daily upload count for user"""
    today = datetime.now(timezone.utc).date().isoformat()
    
    result = await db.user_subscriptions.update_one(
        {"user_id": user_id},
        {
            "$inc": {"daily_uploads_used": 1},
            "$set": {"last_upload_date": today}
        }
    )
    
    return result.modified_count > 0


async def get_plan_features(db, user_id: str, username: str = None) -> Dict:
    """Get all features available for user's plan"""
    
    # Superusers get all features
    if username and is_superuser(username):
        return {
            "plan_level": PlanLevel.BUSINESS,
            "plan_name": "Superuser (Unlimited)",
            "is_superuser": True,
            "features": {
                "bill_upload": True,
                "po_upload": True,
                "lr_upload": True,
                "grn_upload": True,
                "ocr_extraction": True,
                "bizbot_access": True,
                "manual_entry": True,
                "invoice_generation": True,
                "ledger_access": True,
                "customer_management": True,
                "product_management": True,
                "advanced_analytics": True,
                "priority_support": True,
                "custom_branding": True
            },
            "upload_limits": {
                "daily_limit": 999999,
                "remaining": 999999,
                "used": 0
            },
            "subscription": {
                "user_id": user_id,
                "plan_level": PlanLevel.BUSINESS,
                "plan_name": "Superuser (Unlimited)",
                "status": "active",
                "is_superuser": True
            }
        }
    
    subscription = await get_user_subscription(db, user_id, username)
    plan_level = subscription.get("plan_level", PlanLevel.STANDARD)
    plan_config = PLAN_CONFIGS.get(plan_level, PLAN_CONFIGS[PlanLevel.STANDARD])
    
    # Get upload limits
    upload_check = await check_upload_limit(db, user_id, username)
    
    return {
        "plan_level": plan_level,
        "plan_name": plan_config["name"],
        "is_superuser": False,
        "features": plan_config["features"],
        "upload_limits": {
            "daily_limit": plan_config["daily_upload_limit"],
            "remaining": upload_check.get("remaining", 0),
            "used": upload_check.get("uploads_used", 0)
        },
        "subscription": subscription
    }


async def upgrade_user_plan(db, user_id: str, new_plan_level: int, payment_id: str = None) -> Dict:
    """Upgrade user to a new plan"""
    
    if new_plan_level not in PLAN_CONFIGS:
        return {"success": False, "error": "Invalid plan level"}
    
    plan_config = PLAN_CONFIGS[new_plan_level]
    
    # Calculate expiry (30 days from now for paid plans)
    expires_at = None
    if new_plan_level > PlanLevel.STANDARD:
        expires_at = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
    
    # Update subscription
    update_result = await db.user_subscriptions.update_one(
        {"user_id": user_id},
        {
            "$set": {
                "plan_level": new_plan_level,
                "plan_name": plan_config["name"],
                "status": "active",
                "started_at": datetime.now(timezone.utc).isoformat(),
                "expires_at": expires_at,
                "payment_id": payment_id,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        },
        upsert=True
    )
    
    # Log subscription change
    await db.subscription_history.insert_one({
        "user_id": user_id,
        "plan_level": new_plan_level,
        "plan_name": plan_config["name"],
        "payment_id": payment_id,
        "amount": plan_config["price"],
        "timestamp": datetime.now(timezone.utc).isoformat()
    })
    
    return {
        "success": True,
        "plan_level": new_plan_level,
        "plan_name": plan_config["name"],
        "expires_at": expires_at
    }


async def check_feature_access(db, user_id: str, feature_name: str) -> bool:
    """Check if user has access to a specific feature"""
    features = await get_plan_features(db, user_id)
    return features["features"].get(feature_name, False)


async def get_all_plans() -> list:
    """Get all available plans for display"""
    plans = []
    for level, config in PLAN_CONFIGS.items():
        plans.append({
            "level": level,
            "name": config["name"],
            "price": config["price"],
            "daily_upload_limit": config["daily_upload_limit"],
            "features": config["features"],
            "description": config["description"]
        })
    return plans
