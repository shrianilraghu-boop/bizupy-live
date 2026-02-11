#!/usr/bin/env python3
"""
Production Database Initialization Script
Creates indexes for optimal performance with 5k+ daily users
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

async def create_indexes():
    """Create database indexes for production performance"""
    mongo_url = os.environ['MONGO_URL']
    client = AsyncIOMotorClient(mongo_url)
    db = client[os.environ['DB_NAME']]
    
    print("🔧 Creating production database indexes...")
    
    # Users collection
    await db.users.create_index("user_id", unique=True)
    await db.users.create_index("email", unique=True)
    print("✅ Users indexes created")
    
    # User sessions collection
    await db.user_sessions.create_index("session_token", unique=True)
    await db.user_sessions.create_index("user_id")
    await db.user_sessions.create_index("expires_at")
    print("✅ User sessions indexes created")
    
    # Bills collection
    await db.bills.create_index([("user_id", 1), ("upload_date", -1)])
    await db.bills.create_index("id", unique=True)
    print("✅ Bills indexes created")
    
    # Customers collection
    await db.customers.create_index([("user_id", 1), ("name", 1)])
    await db.customers.create_index("id", unique=True)
    await db.customers.create_index([("user_id", 1), ("gstin", 1)])
    print("✅ Customers indexes created")
    
    # Products collection
    await db.products.create_index([("user_id", 1), ("name", 1)])
    await db.products.create_index("id", unique=True)
    print("✅ Products indexes created")
    
    # Invoices collection
    await db.invoices.create_index([("user_id", 1), ("created_at", -1)])
    await db.invoices.create_index("id", unique=True)
    await db.invoices.create_index([("user_id", 1), ("customer_id", 1)])
    await db.invoices.create_index("invoice_number")
    print("✅ Invoices indexes created")
    
    # Purchase Orders collection
    await db.purchase_orders.create_index([("user_id", 1), ("created_at", -1)])
    await db.purchase_orders.create_index("id", unique=True)
    await db.purchase_orders.create_index("po_number")
    print("✅ Purchase Orders indexes created")
    
    # OMC Records collection
    await db.omc_records.create_index([("user_id", 1), ("created_at", -1)])
    await db.omc_records.create_index("id", unique=True)
    await db.omc_records.create_index([("user_id", 1), ("status", 1)])
    await db.omc_records.create_index("invoice_id")
    await db.omc_records.create_index("po_id")
    print("✅ OMC Records indexes created")
    
    # Payment Records collection
    await db.payment_records.create_index([("user_id", 1), ("payment_date", -1)])
    await db.payment_records.create_index("id", unique=True)
    await db.payment_records.create_index("omc_id")
    print("✅ Payment Records indexes created")
    
    # E-Way Bill Records
    await db.ewb_records.create_index([("user_id", 1), ("created_at", -1)])
    await db.ewb_records.create_index("id", unique=True)
    await db.ewb_records.create_index("omc_id")
    print("✅ E-Way Bill indexes created")
    
    # LR Records
    await db.lr_records.create_index([("user_id", 1), ("created_at", -1)])
    await db.lr_records.create_index("id", unique=True)
    await db.lr_records.create_index("omc_id")
    print("✅ LR Records indexes created")
    
    # Audit Logs
    await db.audit_logs.create_index([("user_id", 1), ("timestamp", -1)])
    await db.audit_logs.create_index("entity_id")
    print("✅ Audit Logs indexes created")
    
    # WhatsApp Expenses
    await db.whatsapp_expenses.create_index([("user_id", 1), ("expense_date", -1)])
    await db.whatsapp_expenses.create_index("id", unique=True)
    print("✅ WhatsApp Expenses indexes created")
    
    print("\n🎉 All production indexes created successfully!")
    print("📊 Database is optimized for 5k+ daily users")
    
    client.close()

if __name__ == "__main__":
    asyncio.run(create_indexes())
