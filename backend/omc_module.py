"""
OMC (Order Management Cycle) Module
Complete Indian MSME Trading Lifecycle Management
PO → Dispatch → Payment Collection

This module is ISOLATED and ADDITIVE - does not modify existing code
"""

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
import uuid
import os
import logging
import json
from pathlib import Path
import base64
import io
from PIL import Image
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent

logger = logging.getLogger(__name__)

# ==================== OMC STATUS ENUM ====================
class OMCStatus:
    PO_CAPTURED = "PO_CAPTURED"
    READY = "READY"
    INVOICED = "INVOICED"
    DISPATCHED = "DISPATCHED"
    LR_UPLOADED = "LR_UPLOADED"
    GOODS_RECEIVED = "GOODS_RECEIVED"
    GRN_COMPLETED = "GRN_COMPLETED"
    PARTIALLY_PAID = "PARTIALLY_PAID"
    PAID = "PAID"
    
    @classmethod
    def all(cls):
        return [cls.PO_CAPTURED, cls.READY, cls.INVOICED, cls.DISPATCHED, cls.LR_UPLOADED, 
                cls.GOODS_RECEIVED, cls.GRN_COMPLETED, cls.PARTIALLY_PAID, cls.PAID]
    
    @classmethod
    def validate_transition(cls, from_status: str, to_status: str) -> bool:
        """Validate status transitions - includes skip-GRN option"""
        valid_transitions = {
            cls.PO_CAPTURED: [cls.READY],
            cls.READY: [cls.INVOICED],
            cls.INVOICED: [cls.DISPATCHED],
            cls.DISPATCHED: [cls.LR_UPLOADED],
            cls.LR_UPLOADED: [cls.GOODS_RECEIVED, cls.GRN_COMPLETED],  # Can skip to GRN_COMPLETED
            cls.GOODS_RECEIVED: [cls.GRN_COMPLETED],
            cls.GRN_COMPLETED: [cls.PARTIALLY_PAID, cls.PAID],
            cls.PARTIALLY_PAID: [cls.PAID]
        }
        return to_status in valid_transitions.get(from_status, [])

# ==================== MODELS ====================

class POItem(BaseModel):
    """Purchase Order Item"""
    item_name: str
    quantity: float
    unit: str = "pcs"
    rate: float
    amount: float

class PurchaseOrderCreate(BaseModel):
    """Purchase Order Creation"""
    buyer_name: str
    po_number: str
    items: List[POItem]
    expected_dispatch_date: str
    payment_terms: Optional[str] = None
    buyer_address: Optional[str] = None
    buyer_contact: Optional[str] = None
    notes: Optional[str] = None

class PurchaseOrderResponse(BaseModel):
    """Purchase Order Response"""
    id: str
    user_id: str
    buyer_name: str
    po_number: str
    items: List[Dict[str, Any]]
    total_amount: float
    expected_dispatch_date: Optional[str] = None
    payment_terms: Optional[str] = None
    buyer_address: Optional[str] = None
    buyer_contact: Optional[str] = None
    buyer_email: Optional[str] = None
    buyer_gstin: Optional[str] = None
    seller_name: Optional[str] = None
    seller_address: Optional[str] = None
    seller_gstin: Optional[str] = None
    po_date: Optional[str] = None
    notes: Optional[str] = None
    raw_file_path: Optional[str] = None
    extraction_confidence: float = 0.0
    created_at: str
    updated_at: Optional[str] = None

class OMCCreate(BaseModel):
    """OMC Record Creation"""
    po_id: str

class OMCUpdateStatus(BaseModel):
    """Update OMC Status"""
    status: str
    notes: Optional[str] = None

class OMCResponse(BaseModel):
    """OMC Record Response"""
    id: str
    user_id: str
    po_id: str
    status: str
    invoice_id: Optional[str] = None
    ewb_id: Optional[str] = None
    lr_id: Optional[str] = None
    total_amount: float
    paid_amount: float
    outstanding_amount: float
    created_at: str
    updated_at: str
    status_timeline: List[Dict[str, Any]]

class EWBCreate(BaseModel):
    """E-Way Bill Creation"""
    omc_id: str
    ewb_number: str  # 12-digit
    invoice_id: str

class EWBResponse(BaseModel):
    """E-Way Bill Response"""
    id: str
    user_id: str
    omc_id: str
    ewb_number: str
    invoice_id: str
    created_at: str

class LRCreate(BaseModel):
    """Lorry Receipt Creation"""
    omc_id: str
    lr_number: str
    lr_date: str
    vehicle_number: str
    driver_name: str
    driver_mobile: str
    transport_mode: str  # Road/Rail/Air
    transporter_name: str
    freight_amount: Optional[float] = None
    origin: str
    destination: str

class LRResponse(BaseModel):
    """Lorry Receipt Response"""
    id: str
    user_id: str
    omc_id: str
    lr_number: str
    lr_date: str
    vehicle_number: str
    driver_name: str
    driver_mobile: str
    transport_mode: str
    transporter_name: str
    freight_amount: Optional[float] = None
    origin: str
    destination: str
    file_path: Optional[str] = None
    created_at: str

class OMCInvoiceCreate(BaseModel):
    """Invoice Creation from OMC"""
    omc_id: str
    customer_name: str
    customer_gstin: Optional[str] = None
    customer_address: Optional[str] = None
    items: List[Dict[str, Any]]
    notes: Optional[str] = None

class PaymentRecordCreate(BaseModel):
    """Record Payment"""
    omc_id: str
    amount: float
    payment_date: str
    payment_method: Optional[str] = None
    reference: Optional[str] = None

class GRNCreate(BaseModel):
    """GRN (Goods Receipt Note) Creation - Full Indian MSME Standard"""
    omc_id: str
    grn_number: str
    grn_date: str
    supplier_name: Optional[str] = None
    po_number: Optional[str] = None
    invoice_number: Optional[str] = None
    item_code: Optional[str] = None
    item_description: Optional[str] = None
    hsn_code: Optional[str] = None
    uom: Optional[str] = None
    ordered_qty: Optional[float] = None
    received_qty: Optional[float] = None
    accepted_qty: Optional[float] = None
    rejected_qty: Optional[float] = None
    rate: Optional[float] = None
    item_value: Optional[float] = None
    taxable_value: Optional[float] = None
    gst_rate: Optional[float] = None
    cgst_amount: Optional[float] = None
    sgst_amount: Optional[float] = None
    igst_amount: Optional[float] = None
    stock_type: Optional[str] = None  # Accepted / QC / Rejected
    posting_date: Optional[str] = None
    financial_period: Optional[str] = None
    remarks: Optional[str] = None

class GRNResponse(BaseModel):
    """GRN Response - Full Details"""
    id: str
    user_id: str
    omc_id: str
    grn_number: str
    grn_date: str
    supplier_name: Optional[str] = None
    po_number: Optional[str] = None
    invoice_number: Optional[str] = None
    item_code: Optional[str] = None
    item_description: Optional[str] = None
    hsn_code: Optional[str] = None
    uom: Optional[str] = None
    ordered_qty: Optional[float] = None
    received_qty: Optional[float] = None
    accepted_qty: Optional[float] = None
    rejected_qty: Optional[float] = None
    rate: Optional[float] = None
    item_value: Optional[float] = None
    taxable_value: Optional[float] = None
    gst_rate: Optional[float] = None
    cgst_amount: Optional[float] = None
    sgst_amount: Optional[float] = None
    igst_amount: Optional[float] = None
    stock_type: Optional[str] = None
    posting_date: Optional[str] = None
    financial_period: Optional[str] = None
    remarks: Optional[str] = None
    file_path: Optional[str] = None
    created_at: str

# ==================== HELPER FUNCTIONS ====================

async def extract_po_from_document(file_content: bytes, file_type: str) -> Dict[str, Any]:
    """Extract PO data from PDF/Image using AI"""
    try:
        emergent_key = os.environ.get('EMERGENT_LLM_KEY')
        if not emergent_key:
            raise Exception("EMERGENT_LLM_KEY not found")
        
        # Convert to base64
        if file_type.lower() == 'pdf':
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
            system_message="""You are an expert Purchase Order (PO) extractor for Indian MSME trading.
            
            Extract ALL the following fields from the PO document:
            1. buyer_name (required): Full company/person name
            2. po_number (required): Purchase Order number/ID
            3. po_date: Date of PO
            4. buyer_address: Complete address with pin code
            5. buyer_contact: Phone/mobile number
            6. buyer_email: Email address
            7. buyer_gstin: GST identification number if present
            8. seller_name: Your company/seller name
            9. seller_address: Seller address
            10. seller_gstin: Seller GST number
            11. items (required): Array of items with:
                - item_name: Product/service name
                - item_code: Product code/SKU if present
                - quantity: Numeric quantity
                - unit: Unit of measurement (pcs, kg, etc.)
                - rate: Unit price
                - amount: Total amount for this item (quantity * rate)
                - hsn_code: HSN/SAC code if present
            12. subtotal: Sum of all items before tax
            13. tax_amount: Total tax amount
            14. total_amount: Final amount including tax
            15. expected_dispatch_date: Expected delivery/dispatch date
            16. payment_terms: Payment terms (Net 30, Advance, etc.)
            17. delivery_address: Shipping/delivery address if different
            18. special_instructions: Any special notes or instructions
            
            Return ONLY valid JSON in this exact format:
            {
                "buyer_name": "...",
                "po_number": "...",
                "po_date": "YYYY-MM-DD or null",
                "buyer_address": "...",
                "buyer_contact": "...",
                "buyer_email": "...",
                "buyer_gstin": "...",
                "seller_name": "...",
                "seller_address": "...",
                "seller_gstin": "...",
                "items": [
                    {
                        "item_name": "...",
                        "item_code": "...",
                        "quantity": 0,
                        "unit": "pcs",
                        "rate": 0,
                        "amount": 0,
                        "hsn_code": "..."
                    }
                ],
                "subtotal": 0,
                "tax_amount": 0,
                "total_amount": 0,
                "expected_dispatch_date": "YYYY-MM-DD or null",
                "payment_terms": "...",
                "delivery_address": "...",
                "special_instructions": "...",
                "confidence_score": 0.95
            }
            
            If a field is not found in the document, use null. Be thorough and extract ALL visible information."""
        ).with_model("openai", "gpt-5.2")
        
        image_content = ImageContent(image_base64=image_base64)
        user_message = UserMessage(
            text="Please carefully analyze this Purchase Order document and extract ALL the information mentioned in the system prompt. Return complete JSON with all fields populated where data is available.",
            file_contents=[image_content]
        )
        
        response = await chat.send_message(user_message)
        
        # Parse JSON response
        response_text = response.strip()
        if response_text.startswith('```'):
            response_text = response_text.split('\n', 1)[1].rsplit('\n', 1)[0].strip()
            if response_text.startswith('json'):
                response_text = response_text[4:].strip()
        
        data = json.loads(response_text)
        return data
        
    except Exception as e:
        logger.error(f"Error extracting PO: {str(e)}")
        return {"confidence_score": 0.0, "error": str(e)}

async def extract_grn_from_document(file_content: bytes, file_type: str) -> Dict[str, Any]:
    """Extract GRN data from PDF/Image using AI"""
    try:
        emergent_key = os.environ.get('EMERGENT_LLM_KEY')
        if not emergent_key:
            raise Exception("EMERGENT_LLM_KEY not found")
        
        # Convert to base64
        if file_type.lower() == 'pdf':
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
            system_message="""You are an expert GRN (Goods Receipt Note) extractor for Indian MSME inventory management.
            Extract ALL fields: grn_number, grn_date, supplier_name, po_number, invoice_number, item_code, item_description, 
            hsn_code, uom, ordered_qty, received_qty, accepted_qty, rejected_qty, rate, item_value, taxable_value, 
            gst_rate, cgst_amount, sgst_amount, igst_amount, stock_type, posting_date, financial_period, remarks.
            Return ONLY valid JSON. If field not found, use null. Include confidence_score (0-1)."""
        ).with_model("openai", "gpt-5.2")
        
        image_content = ImageContent(image_base64=image_base64)
        user_message = UserMessage(
            text="Extract GRN (Goods Receipt Note) details from this document and return as JSON with all fields.",
            file_contents=[image_content]
        )
        
        response = await chat.send_message(user_message)
        
        # Parse JSON response
        response_text = response.strip()
        if response_text.startswith('```'):
            response_text = response_text.split('\n', 1)[1].rsplit('\n', 1)[0].strip()
            if response_text.startswith('json'):
                response_text = response_text[4:].strip()
        
        data = json.loads(response_text)
        return data
        
    except Exception as e:
        logger.error(f"Error extracting GRN: {str(e)}")
        return {"confidence_score": 0.0, "error": str(e)}

def calculate_total_from_items(items: List[Dict[str, Any]]) -> float:
    """Calculate total amount from items"""
    return sum(item.get('amount', 0) for item in items)

# ==================== OMC ROUTER ====================

omc_router = APIRouter(prefix="/omc", tags=["OMC"])

# ==================== PURCHASE ORDER ENDPOINTS ====================

@omc_router.post("/purchase-orders", response_model=PurchaseOrderResponse)
async def create_purchase_order(po: PurchaseOrderCreate, user: dict, db):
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

@omc_router.post("/purchase-orders/upload")
async def upload_po_from_file(
    file: UploadFile = File(...),
    user: dict = None,
    db = None
):
    """Upload PO from file (PDF/Image) - AI extraction"""
    allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'application/pdf']
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type")
    
    try:
        file_content = await file.read()
        file_type = 'pdf' if file.content_type == 'application/pdf' else 'image'
        
        # Save raw file
        file_id = str(uuid.uuid4())
        file_ext = file.filename.split('.')[-1] if '.' in file.filename else 'pdf'
        file_path = Path(os.environ.get('UPLOADS_DIR', '/app/backend/uploads')) / f"po_{file_id}.{file_ext}"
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

@omc_router.get("/purchase-orders", response_model=List[PurchaseOrderResponse])
async def get_purchase_orders(user: dict, db, skip: int = 0, limit: int = 50):
    """Get all Purchase Orders"""
    pos = await db.purchase_orders.find(
        {"user_id": user['user_id']},
        {"_id": 0}
    ).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    return [PurchaseOrderResponse(**po) for po in pos]

@omc_router.get("/purchase-orders/{po_id}", response_model=PurchaseOrderResponse)
async def get_purchase_order(po_id: str, user: dict, db):
    """Get single Purchase Order"""
    po = await db.purchase_orders.find_one({"id": po_id, "user_id": user['user_id']}, {"_id": 0})
    if not po:
        raise HTTPException(status_code=404, detail="PO not found")
    return PurchaseOrderResponse(**po)

# ==================== OMC ENDPOINTS ====================

@omc_router.get("/records", response_model=List[OMCResponse])
async def get_omc_records(user: dict, db, status: Optional[str] = None, skip: int = 0, limit: int = 50):
    """Get all OMC records with optional status filter"""
    query = {"user_id": user['user_id']}
    if status:
        query["status"] = status
    
    omcs = await db.omc_records.find(query, {"_id": 0})\
        .sort("updated_at", -1).skip(skip).limit(limit).to_list(limit)
    return [OMCResponse(**omc) for omc in omcs]

@omc_router.get("/records/{omc_id}", response_model=OMCResponse)
async def get_omc_record(omc_id: str, user: dict, db):
    """Get single OMC record"""
    omc = await db.omc_records.find_one({"id": omc_id, "user_id": user['user_id']}, {"_id": 0})
    if not omc:
        raise HTTPException(status_code=404, detail="OMC record not found")
    return OMCResponse(**omc)

@omc_router.put("/records/{omc_id}/status")
async def update_omc_status(omc_id: str, update: OMCUpdateStatus, user: dict, db):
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

# ==================== E-WAY BILL ENDPOINTS ====================

@omc_router.post("/ewb", response_model=EWBResponse)
async def create_ewb(ewb: EWBCreate, user: dict, db):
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

@omc_router.get("/ewb/{ewb_id}", response_model=EWBResponse)
async def get_ewb(ewb_id: str, user: dict, db):
    """Get E-Way Bill"""
    ewb = await db.ewb_records.find_one({"id": ewb_id, "user_id": user['user_id']}, {"_id": 0})
    if not ewb:
        raise HTTPException(status_code=404, detail="EWB not found")
    return EWBResponse(**ewb)

# ==================== LR ENDPOINTS ====================

@omc_router.post("/lr", response_model=LRResponse)
async def create_lr(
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
    user: dict = None,
    db = None
):
    """Create Lorry Receipt"""
    omc = await db.omc_records.find_one({"id": omc_id, "user_id": user['user_id']})
    if not omc:
        raise HTTPException(status_code=404, detail="OMC record not found")
    
    file_path = None
    if file:
        file_id = str(uuid.uuid4())
        file_ext = file.filename.split('.')[-1] if '.' in file.filename else 'pdf'
        file_path = Path(os.environ.get('UPLOADS_DIR', '/app/backend/uploads')) / f"lr_{file_id}.{file_ext}"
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

@omc_router.get("/lr/{lr_id}", response_model=LRResponse)
async def get_lr(lr_id: str, user: dict, db):
    """Get Lorry Receipt"""
    lr = await db.lr_records.find_one({"id": lr_id, "user_id": user['user_id']}, {"_id": 0})
    if not lr:
        raise HTTPException(status_code=404, detail="LR not found")
    return LRResponse(**lr)

# ==================== INVOICE FROM OMC ====================

@omc_router.post("/invoice")
async def create_invoice_from_omc(invoice: OMCInvoiceCreate, user: dict, db):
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
    
    invoice_data = {
        "id": str(uuid.uuid4()),
        "user_id": user['user_id'],
        "omc_id": invoice.omc_id,
        "invoice_number": invoice_number,
        "invoice_date": datetime.now(timezone.utc).isoformat(),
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
    
    await db.invoices.insert_one(invoice_data)
    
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
    
    return {"message": "Invoice created successfully", "invoice_id": invoice_data['id']}

# ==================== PAYMENT RECORDING ====================

@omc_router.post("/payment")
async def record_payment(payment: PaymentRecordCreate, user: dict, db):
    """Record payment for OMC"""
    omc = await db.omc_records.find_one({"id": payment.omc_id, "user_id": user['user_id']})
    if not omc:
        raise HTTPException(status_code=404, detail="OMC record not found")
    
    paid_amount = omc.get('paid_amount', 0.0) + payment.amount
    outstanding = omc['total_amount'] - paid_amount
    
    # Determine new status
    if outstanding <= 0:
        new_status = OMCStatus.PAID
    elif paid_amount > 0:
        new_status = OMCStatus.PARTIALLY_PAID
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
        "notes": f"Payment recorded: ₹{payment.amount:,.2f}"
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

# ==================== DASHBOARD STATS ====================

@omc_router.get("/stats")
async def get_omc_stats(user: dict, db):
    """Get OMC dashboard statistics"""
    total_omcs = await db.omc_records.count_documents({"user_id": user['user_id']})
    
    # Count by status
    status_counts = {}
    for status in OMCStatus.all():
        count = await db.omc_records.count_documents({"user_id": user['user_id'], "status": status})
        status_counts[status] = count
    
    # Completed orders (PAID + GRN_COMPLETED)
    completed_orders = status_counts.get(OMCStatus.PAID, 0) + status_counts.get(OMCStatus.GRN_COMPLETED, 0)
    
    # Total value
    omcs = await db.omc_records.find({"user_id": user['user_id']}, {"_id": 0}).to_list(1000)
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
        "completed_orders": completed_orders,
        "total_value": total_value,
        "overdue_pos": overdue_count
    }

# ==================== OMC PDF GENERATION ====================

@omc_router.get("/pdf/{omc_id}")
async def generate_omc_pdf(omc_id: str, user: dict, db):
    """Generate comprehensive OMC PDF with all details"""
    try:
        # Fetch OMC record
        omc = await db.omc_records.find_one({"id": omc_id, "user_id": user['user_id']}, {"_id": 0})
        if not omc:
            raise HTTPException(status_code=404, detail="OMC not found")
        
        # Fetch related data
        po = await db.purchase_orders.find_one({"id": omc['po_id']}, {"_id": 0})
        invoice = None
        if omc.get('invoice_id'):
            invoice = await db.invoices.find_one({"id": omc['invoice_id']}, {"_id": 0})
        
        lr = None
        if omc.get('lr_id'):
            lr = await db.lr_records.find_one({"id": omc['lr_id']}, {"_id": 0})
        
        ewb = None
        if omc.get('ewb_id'):
            ewb = await db.ewb_records.find_one({"id": omc['ewb_id']}, {"_id": 0})
        
        # Payment records
        payments = await db.payment_records.find({"omc_id": omc_id}, {"_id": 0}).to_list(100)
        
        # Build timeline rows
        timeline_rows = []
        for entry in omc.get('status_timeline', []):
            status = entry.get('status', '')
            timestamp = entry.get('timestamp', '')[:19]
            notes = entry.get('notes', '')
            timeline_rows.append(f"<tr><td>{status}</td><td>{timestamp}</td><td>{notes}</td></tr>")
        timeline_html = ''.join(timeline_rows)
        
        # Generate HTML content for PDF
        html_content = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; padding: 20px; }}
                h1 {{ color: #0F766E; }}
                h2 {{ color: #334155; border-bottom: 2px solid #0F766E; padding-bottom: 5px; }}
                table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #0F766E; color: white; }}
                .section {{ margin: 30px 0; }}
                .status {{ font-weight: bold; color: #0F766E; }}
            </style>
        </head>
        <body>
            <h1>Order Management Cycle Report</h1>
            <p><strong>PO Number:</strong> {po.get('po_number', 'N/A')}</p>
            <p><strong>Status:</strong> <span class="status">{omc['status']}</span></p>
            <p><strong>Generated:</strong> {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')}</p>
            
            <div class="section">
                <h2>Purchase Order Details</h2>
                <p><strong>Buyer:</strong> {po.get('buyer_name', 'N/A')}</p>
                <p><strong>Address:</strong> {po.get('buyer_address', 'N/A')}</p>
                <p><strong>Contact:</strong> {po.get('buyer_contact', 'N/A')}</p>
                <p><strong>Expected Dispatch:</strong> {po.get('expected_dispatch_date', 'N/A')}</p>
                <p><strong>Payment Terms:</strong> {po.get('payment_terms', 'N/A')}</p>
                
                <table>
                    <tr><th>Item</th><th>Quantity</th><th>Rate</th><th>Amount</th></tr>
                    {''.join([f"<tr><td>{item.get('item_name')}</td><td>{item.get('quantity')} {item.get('unit', '')}</td><td>Rs.{item.get('rate', 0):,.2f}</td><td>Rs.{item.get('amount', 0):,.2f}</td></tr>" for item in po.get('items', [])])}
                    <tr><th colspan="3">Total</th><th>Rs.{po.get('total_amount', 0):,.2f}</th></tr>
                </table>
            </div>
            
            {f'''<div class="section">
                <h2>Invoice Details</h2>
                <p><strong>Invoice Number:</strong> {invoice.get('invoice_number', 'N/A')}</p>
                <p><strong>Invoice Date:</strong> {invoice.get('invoice_date', 'N/A')[:10]}</p>
                <p><strong>Customer GSTIN:</strong> {invoice.get('customer_gstin', 'N/A')}</p>
                <p><strong>Subtotal:</strong> Rs.{invoice.get('subtotal', 0):,.2f}</p>
                <p><strong>CGST:</strong> Rs.{invoice.get('cgst', 0):,.2f}</p>
                <p><strong>SGST:</strong> Rs.{invoice.get('sgst', 0):,.2f}</p>
                <p><strong>IGST:</strong> Rs.{invoice.get('igst', 0):,.2f}</p>
                <p><strong>Total Amount:</strong> Rs.{invoice.get('total_amount', 0):,.2f}</p>
            </div>''' if invoice else ''}
            
            {f'''<div class="section">
                <h2>Lorry Receipt (LR) Details</h2>
                <p><strong>LR Number:</strong> {lr.get('lr_number', 'N/A')}</p>
                <p><strong>LR Date:</strong> {lr.get('lr_date', 'N/A')}</p>
                <p><strong>Vehicle Number:</strong> {lr.get('vehicle_number', 'N/A')}</p>
                <p><strong>Driver Name:</strong> {lr.get('driver_name', 'N/A')}</p>
                <p><strong>Driver Mobile:</strong> {lr.get('driver_mobile', 'N/A')}</p>
                <p><strong>Transport Mode:</strong> {lr.get('transport_mode', 'N/A')}</p>
                <p><strong>Transporter:</strong> {lr.get('transporter_name', 'N/A')}</p>
                <p><strong>Origin:</strong> {lr.get('origin', 'N/A')}</p>
                <p><strong>Destination:</strong> {lr.get('destination', 'N/A')}</p>
                <p><strong>Freight:</strong> Rs.{lr.get('freight_amount', 0):,.2f}</p>
            </div>''' if lr else ''}
            
            {f'''<div class="section">
                <h2>E-Way Bill</h2>
                <p><strong>EWB Number:</strong> {ewb.get('ewb_number', 'N/A')}</p>
            </div>''' if ewb else ''}
            
            <div class="section">
                <h2>GRN Status</h2>
                <p><strong>Goods Received:</strong> {'Yes' if omc['status'] in [OMCStatus.GOODS_RECEIVED, OMCStatus.GRN_COMPLETED, OMCStatus.PARTIALLY_PAID, OMCStatus.PAID] else 'Pending'}</p>
                <p><strong>GRN Completed:</strong> {'Yes' if omc['status'] in [OMCStatus.GRN_COMPLETED, OMCStatus.PARTIALLY_PAID, OMCStatus.PAID] else 'Pending'}</p>
            </div>
            
            <div class="section">
                <h2>Payment Status</h2>
                <p><strong>Total Amount:</strong> Rs.{omc.get('total_amount', 0):,.2f}</p>
                <p><strong>Paid Amount:</strong> Rs.{omc.get('paid_amount', 0):,.2f}</p>
                <p><strong>Outstanding:</strong> Rs.{omc.get('outstanding_amount', 0):,.2f}</p>
                
                {f'''<table>
                    <tr><th>Date</th><th>Amount</th><th>Method</th><th>Reference</th></tr>
                    {''.join([f"<tr><td>{p.get('payment_date', 'N/A')}</td><td>Rs.{p.get('amount', 0):,.2f}</td><td>{p.get('payment_method', 'N/A')}</td><td>{p.get('reference', 'N/A')}</td></tr>" for p in payments])}
                </table>''' if payments else '<p>No payments recorded yet</p>'}
            </div>
            
            <div class="section">
                <h2>Status Timeline</h2>
                <table>
                    <tr><th>Status</th><th>Timestamp</th><th>Notes</th></tr>
                    {timeline_html}
                </table>
            </div>
        </body>
        </html>
        """
        
        # For now, return HTML (can be converted to PDF using external library)
        return {"html": html_content, "po_number": po.get('po_number')}
        
    except Exception as e:
        logger.error(f"Error generating OMC PDF: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== SEARCH PO ====================

@omc_router.get("/search")
async def search_po(query: str, user: dict, db):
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

# ==================== PUBLIC ORDER VIEW (NO AUTH) ====================

@omc_router.get("/public/{omc_id}")
async def get_public_order_view(omc_id: str, db):
    """Get public order view - NO authentication required"""
    try:
        omc = await db.omc_records.find_one({"id": omc_id}, {"_id": 0})
        if not omc:
            raise HTTPException(status_code=404, detail="Order not found")
        
        po = await db.purchase_orders.find_one({"id": omc['po_id']}, {"_id": 0})
        
        return {
            "po_number": po.get('po_number') if po else 'N/A',
            "status": omc['status'],
            "invoice_value": omc.get('total_amount', 0),
            "paid_amount": omc.get('paid_amount', 0),
            "outstanding_amount": omc.get('outstanding_amount', 0),
            "status_timeline": omc.get('status_timeline', [])
        }
    except Exception as e:
        logger.error(f"Error fetching public order: {str(e)}")
        raise HTTPException(status_code=404, detail="Order not found")
