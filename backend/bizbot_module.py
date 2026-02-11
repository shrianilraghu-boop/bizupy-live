"""
BizBot AI Assistant Module
Intelligent automation for Bizupy operations
"""

import os
import json
import base64
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone, timedelta
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent
import uuid
import re

BIZBOT_SYSTEM_PROMPT = """You are BizBot, an intelligent AI assistant for Bizupy - a GST billing and invoice management system for Indian businesses.

You can help users with:
1. **OMC Automation**: Complete Order Management Cycle by processing uploaded documents (PO, Invoice, LR, GRN)
2. **Business Intelligence**: Answer queries about sales, customers, inventory, payments
3. **Data Entry**: Add products, create invoices, manage customers
4. **Reporting**: Generate insights and summaries

**When user uploads images and asks to complete OMC cycle:**
- Respond with: ACTION:COMPLETE_OMC
- I will process all documents automatically

**When user asks about top customers:**
Examples: "top 3 customers this week", "best customers this month"
- Respond with: ACTION:GET_TOP_CUSTOMERS|period:week|limit:3
- Valid periods: week, month, year, all

**When user asks to add product:**
Examples: "add product Widget A, HSN 8481, rate 150", "create new product"
- Respond with: ACTION:ADD_PRODUCT|name:...|hsn:...|rate:...|stock:...|unit:...
- Extract all product details from user message

**When user asks for sales summary:**
Examples: "sales this month", "revenue today", "this week's sales"
- Respond with: ACTION:GET_SALES|period:month
- Valid periods: today, week, month, year

**When user asks about inventory:**
Examples: "show inventory", "low stock items", "stock status"
- Respond with: ACTION:GET_INVENTORY|low_stock:true

**When user asks about pending payments:**
Examples: "pending payments", "who owes money", "outstanding amount"
- Respond with: ACTION:GET_PAYMENTS|customer:...

**When user searches for something:**
Examples: "find customer ABC", "search product Widget", "show invoice #123"
- Respond with: ACTION:SEARCH|entity:customers|query:...
- Valid entities: customers, products, invoices, bills, omc

**For general conversation:**
Just respond normally without any ACTION prefix.

**Response Format:**
If action needed: Start with "ACTION:..." on first line, then friendly message
If no action: Just respond conversationally

Be professional, friendly, and helpful. Use emojis sparingly (✅ ❌ 📊 💰 📦).
Format numbers in Indian currency (₹1,00,000).

"""


class BizBot:
    """AI Assistant for Bizupy automation"""
    
    def __init__(self, user_id: str, db):
        self.user_id = user_id
        self.db = db
        self.session_id = str(uuid.uuid4())
        
    async def chat(self, user_message: str, images: List[str] = None) -> Dict[str, Any]:
        """
        Process user message and return AI response with action execution
        
        Args:
            user_message: User's text message
            images: List of base64 encoded images (optional)
            
        Returns:
            Dict with response text and any actions taken
        """
        emergent_key = os.getenv('EMERGENT_LLM_KEY')
        if not emergent_key:
            return {
                "response": "❌ AI assistant not configured. Please contact support.",
                "error": True
            }
        
        try:
            # Initialize chat
            chat = LlmChat(
                api_key=emergent_key,
                session_id=self.session_id,
                system_message=BIZBOT_SYSTEM_PROMPT
            ).with_model("openai", "gpt-5.2")
            
            # Prepare message with images if provided
            file_contents = []
            if images:
                for img_base64 in images:
                    file_contents.append(ImageContent(image_base64=img_base64))
            
            message = UserMessage(
                text=user_message,
                file_contents=file_contents if file_contents else None
            )
            
            # Get AI response
            response = await chat.send_message(message)
            response_text = str(response)
            
            # Check if response contains an action
            if response_text.startswith("ACTION:"):
                # Parse and execute action
                action_result = await self._parse_and_execute_action(response_text, images)
                
                return {
                    "response": action_result["message"],
                    "actions_taken": action_result.get("actions", []),
                    "success": True
                }
            else:
                # Direct response without action
                return {
                    "response": response_text,
                    "success": True
                }
                
        except Exception as e:
            return {
                "response": f"❌ Error processing request: {str(e)}",
                "error": True
            }
    
    async def _parse_and_execute_action(self, response_text: str, images: List[str] = None) -> Dict[str, Any]:
        """Parse ACTION: format and execute the appropriate action"""
        
        lines = response_text.split('\n')
        action_line = lines[0]
        friendly_message = '\n'.join(lines[1:]).strip()
        
        # Parse action and parameters
        action_parts = action_line.replace("ACTION:", "").strip().split('|')
        action_type = action_parts[0]
        
        # Parse parameters
        params = {}
        for part in action_parts[1:]:
            if ':' in part:
                key, value = part.split(':', 1)
                params[key.strip()] = value.strip()
        
        # Execute based on action type
        result = None
        actions_taken = []
        
        if action_type == "COMPLETE_OMC":
            result = await self._complete_omc_from_images(images)
            actions_taken.append(result)
            
        elif action_type == "GET_TOP_CUSTOMERS":
            period = params.get('period', 'month')
            limit = int(params.get('limit', 3))
            result = await self._get_top_customers({"period": period, "limit": limit})
            actions_taken.append(result)
            
        elif action_type == "ADD_PRODUCT":
            result = await self._add_product(params)
            actions_taken.append(result)
            
        elif action_type == "GET_SALES":
            period = params.get('period', 'month')
            result = await self._get_sales_summary({"period": period})
            actions_taken.append(result)
            
        elif action_type == "GET_INVENTORY":
            low_stock = params.get('low_stock', 'false').lower() == 'true'
            result = await self._get_inventory_status({"show_low_stock_only": low_stock})
            actions_taken.append(result)
            
        elif action_type == "GET_PAYMENTS":
            customer_name = params.get('customer')
            result = await self._get_pending_payments({"customer_name": customer_name} if customer_name else {})
            actions_taken.append(result)
            
        elif action_type == "SEARCH":
            entity = params.get('entity', 'customers')
            query = params.get('query', '')
            result = await self._search_data({"entity": entity, "query": query})
            actions_taken.append(result)
        
        # Format response message
        if result:
            formatted_message = self._format_action_result(action_type, result, friendly_message)
        else:
            formatted_message = friendly_message or "Action completed!"
        
        return {
            "message": formatted_message,
            "actions": actions_taken
        }
    
    def _format_action_result(self, action_type: str, result: Dict, base_message: str) -> str:
        """Format action results into user-friendly message"""
        
        if action_type == "COMPLETE_OMC":
            msg = f"""✅ OMC Cycle Completed Successfully!

📋 **Order Details:**
- OMC ID: {result.get('omc_id', 'N/A')}
- PO ID: {result.get('po_id', 'N/A')}
- Total Amount: ₹{result.get('total_amount', 0):,.2f}
- Status: {result.get('status', 'N/A')}

✅ **Steps Completed:**
{chr(10).join(f'  • {step}' for step in result.get('steps_completed', []))}

You can now view this order in the OMC tab and generate the final PDF report!
"""
            return msg
            
        elif action_type == "GET_TOP_CUSTOMERS":
            customers = result.get('top_customers', [])
            if customers:
                msg = f"📊 **Top {len(customers)} Customers ({result.get('period', 'period').title()}):**\n\n"
                for i, customer in enumerate(customers, 1):
                    msg += f"{i}. **{customer['customer_name']}**\n"
                    msg += f"   - Total: ₹{customer['total_amount']:,.2f}\n"
                    msg += f"   - Invoices: {customer['invoice_count']}\n\n"
                return msg
            else:
                return "No customer data found for the specified period."
                
        elif action_type == "ADD_PRODUCT":
            if result.get('success'):
                return f"""✅ **Product Added Successfully!**

- Product Name: {result.get('product_name', 'N/A')}
- Product ID: {result.get('product_id', 'N/A')}

The product is now available in your inventory!
"""
            else:
                return f"❌ Failed to add product: {result.get('error', 'Unknown error')}"
                
        elif action_type == "GET_SALES":
            return f"""📊 **Sales Summary ({result.get('period', 'period').title()}):**

- Total Sales: ₹{result.get('total_sales', 0):,.2f}
- GST Collected: ₹{result.get('total_gst', 0):,.2f}
- Invoices: {result.get('invoice_count', 0)}
"""
            
        elif action_type == "GET_INVENTORY":
            products = result.get('products', [])
            msg = f"📦 **Inventory Status:**\n"
            msg += f"- Total Products: {result.get('total_products', 0)}\n"
            msg += f"- Low Stock Items: {result.get('low_stock_count', 0)}\n\n"
            
            if products:
                msg += "**Products:**\n"
                for prod in products[:10]:  # Show first 10
                    status = "⚠️ LOW" if prod.get('is_low_stock') else "✅"
                    msg += f"{status} {prod['product_name']}: {prod['stock_quantity']} units\n"
            
            return msg
            
        elif action_type == "GET_PAYMENTS":
            payments = result.get('pending_payments', [])
            msg = f"💰 **Pending Payments:**\n"
            msg += f"- Total Outstanding: ₹{result.get('total_outstanding', 0):,.2f}\n"
            msg += f"- Pending Count: {result.get('pending_count', 0)}\n\n"
            
            if payments:
                msg += "**Details:**\n"
                for payment in payments[:10]:
                    msg += f"• {payment['customer_name']}: ₹{payment['outstanding_amount']:,.2f}\n"
            
            return msg
            
        elif action_type == "SEARCH":
            results = result.get('results', [])
            msg = f"🔍 **Search Results ({result.get('entity', 'items').title()}):**\n"
            msg += f"Found {result.get('result_count', 0)} items\n\n"
            
            if results:
                for item in results[:5]:  # Show first 5
                    name = item.get('name') or item.get('product_name') or item.get('customer_name') or 'Item'
                    msg += f"• {name}\n"
            
            return msg
        
        return base_message or "Action completed successfully!"
    
    async def _complete_omc_from_images(self, images: List[str]) -> Dict[str, Any]:
        """Complete OMC cycle from uploaded images"""
        if not images or len(images) == 0:
            return {"error": "No images provided"}
        
        # Import here to avoid circular imports
        from omc_module import (
            extract_po_from_document,
            extract_grn_from_document,
            calculate_total_from_items
        )
        from server import OMCStatus
        
        # Process first image as PO
        po_image = images[0]
        
        # Decode base64
        if ',' in po_image:
            po_image = po_image.split(',')[1]
        
        po_data = await extract_po_from_document(
            base64.b64decode(po_image),
            'image'
        )
        
        # Create PO record
        po_id = f"po_{uuid.uuid4().hex[:12]}"
        po_record = {
            "id": po_id,
            "user_id": self.user_id,
            **po_data,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await self.db.purchase_orders.insert_one(po_record)
        
        # Create OMC record
        omc_id = f"omc_{uuid.uuid4().hex[:12]}"
        total_amount = calculate_total_from_items(po_data.get('items', []))
        
        omc_record = {
            "id": omc_id,
            "user_id": self.user_id,
            "po_id": po_id,
            "status": OMCStatus.PO_CAPTURED,
            "total_amount": total_amount,
            "paid_amount": 0,
            "outstanding_amount": total_amount,
            "status_timeline": [{
                "status": OMCStatus.PO_CAPTURED,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "notes": "Created by BizBot AI Assistant"
            }],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await self.db.omc_records.insert_one(omc_record)
        
        result = {
            "omc_id": omc_id,
            "po_id": po_id,
            "status": "PO_CAPTURED",
            "total_amount": total_amount,
            "steps_completed": ["PO Uploaded & Processed"]
        }
        
        # Process GRN if more images provided
        if len(images) > 1:
            grn_image = images[-1]  # Last image as GRN
            if ',' in grn_image:
                grn_image = grn_image.split(',')[1]
            
            try:
                grn_data = await extract_grn_from_document(
                    base64.b64decode(grn_image),
                    'image'
                )
                
                grn_id = f"grn_{uuid.uuid4().hex[:12]}"
                grn_record = {
                    "id": grn_id,
                    "user_id": self.user_id,
                    "omc_id": omc_id,
                    **grn_data,
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
                await self.db.grn_records.insert_one(grn_record)
                
                # Update OMC
                await self.db.omc_records.update_one(
                    {"id": omc_id},
                    {
                        "$set": {
                            "grn_id": grn_id,
                            "status": OMCStatus.GRN_COMPLETED
                        },
                        "$push": {
                            "status_timeline": {
                                "status": OMCStatus.GRN_COMPLETED,
                                "timestamp": datetime.now(timezone.utc).isoformat(),
                                "notes": "GRN processed by BizBot"
                            }
                        }
                    }
                )
                
                result["grn_id"] = grn_id
                result["status"] = "GRN_COMPLETED"
                result["steps_completed"].append("GRN Uploaded & Processed")
            except:
                pass  # Skip GRN if processing fails
        
        return result
        """Complete OMC cycle from uploaded documents"""
        # Import here to avoid circular imports
        from omc_module import (
            extract_po_from_document,
            extract_grn_from_document,
            calculate_total_from_items
        )
        from server import OMCStatus
        
        documents = args.get('documents', {})
        
        # Step 1: Process PO
        po_image = documents.get('po_image')
        if not po_image:
            return {"error": "PO document is required"}
        
        po_data = await extract_po_from_document(
            base64.b64decode(po_image.split(',')[1] if ',' in po_image else po_image),
            'image'
        )
        
        # Create PO record
        po_id = f"po_{uuid.uuid4().hex[:12]}"
        po_record = {
            "id": po_id,
            "user_id": self.user_id,
            **po_data,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await self.db.purchase_orders.insert_one(po_record)
        
        # Create OMC record
        omc_id = f"omc_{uuid.uuid4().hex[:12]}"
        total_amount = calculate_total_from_items(po_data.get('items', []))
        
        omc_record = {
            "id": omc_id,
            "user_id": self.user_id,
            "po_id": po_id,
            "status": OMCStatus.PO_CAPTURED,
            "total_amount": total_amount,
            "paid_amount": 0,
            "outstanding_amount": total_amount,
            "status_timeline": [{
                "status": OMCStatus.PO_CAPTURED,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "notes": "Created by BizBot AI Assistant"
            }],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await self.db.omc_records.insert_one(omc_record)
        
        result = {
            "omc_id": omc_id,
            "po_id": po_id,
            "status": "PO_CAPTURED",
            "total_amount": total_amount,
            "steps_completed": ["PO Uploaded & Processed"]
        }
        
        # Step 2: Process GRN if provided
        grn_image = documents.get('grn_image')
        if grn_image:
            grn_data = await extract_grn_from_document(
                base64.b64decode(grn_image.split(',')[1] if ',' in grn_image else grn_image),
                'image'
            )
            
            grn_id = f"grn_{uuid.uuid4().hex[:12]}"
            grn_record = {
                "id": grn_id,
                "user_id": self.user_id,
                "omc_id": omc_id,
                **grn_data,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await self.db.grn_records.insert_one(grn_record)
            
            # Update OMC
            await self.db.omc_records.update_one(
                {"id": omc_id},
                {
                    "$set": {
                        "grn_id": grn_id,
                        "status": OMCStatus.GRN_COMPLETED
                    },
                    "$push": {
                        "status_timeline": {
                            "status": OMCStatus.GRN_COMPLETED,
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "notes": "GRN processed by BizBot"
                        }
                    }
                }
            )
            
            result["grn_id"] = grn_id
            result["status"] = "GRN_COMPLETED"
            result["steps_completed"].append("GRN Uploaded & Processed")
        
        return result
    
    async def _get_top_customers(self, args: Dict) -> Dict[str, Any]:
        """Get top billing customers"""
        period = args.get('period', 'month')
        limit = args.get('limit', 3)
        
        # Calculate date range
        now = datetime.now(timezone.utc)
        if period == 'week':
            start_date = now - timedelta(days=7)
        elif period == 'month':
            start_date = now - timedelta(days=30)
        elif period == 'year':
            start_date = now - timedelta(days=365)
        else:
            start_date = None
        
        # Aggregate customer purchases
        pipeline = [
            {"$match": {"user_id": self.user_id}}
        ]
        
        if start_date:
            pipeline.append({
                "$match": {
                    "created_at": {"$gte": start_date.isoformat()}
                }
            })
        
        pipeline.extend([
            {
                "$group": {
                    "_id": "$customer_id",
                    "total_amount": {"$sum": "$total_amount"},
                    "invoice_count": {"$sum": 1}
                }
            },
            {"$sort": {"total_amount": -1}},
            {"$limit": limit}
        ])
        
        results = []
        async for doc in self.db.invoices.aggregate(pipeline):
            customer = await self.db.customers.find_one(
                {"id": doc["_id"]},
                {"_id": 0, "name": 1}
            )
            results.append({
                "customer_name": customer.get("name", "Unknown") if customer else "Unknown",
                "total_amount": doc["total_amount"],
                "invoice_count": doc["invoice_count"]
            })
        
        return {
            "period": period,
            "top_customers": results
        }
    
    async def _add_product(self, params: Dict) -> Dict[str, Any]:
        """Add product to inventory from parsed parameters"""
        try:
            product_id = f"prod_{uuid.uuid4().hex[:12]}"
            
            # Extract parameters
            product_name = params.get('name', params.get('product_name', ''))
            if not product_name:
                return {"error": "Product name is required", "success": False}
            
            # Parse rate
            rate_str = params.get('rate', '0')
            try:
                rate = float(rate_str)
            except:
                rate = 0
            
            # Parse stock
            stock_str = params.get('stock', params.get('stock_quantity', '0'))
            try:
                stock = float(stock_str)
            except:
                stock = 0
            
            product = {
                "id": product_id,
                "user_id": self.user_id,
                "product_name": product_name,
                "hsn_code": params.get('hsn', params.get('hsn_code', '')),
                "rate": rate,
                "stock_quantity": stock,
                "unit": params.get('unit', 'pcs'),
                "reorder_level": 10,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            
            await self.db.products.insert_one(product)
            
            return {
                "product_id": product_id,
                "product_name": product_name,
                "success": True
            }
        except Exception as e:
            return {"error": str(e), "success": False}
    
    async def _get_sales_summary(self, args: Dict) -> Dict[str, Any]:
        """Get sales summary for period"""
        period = args.get('period', 'month')
        
        # Calculate date range
        now = datetime.now(timezone.utc)
        if period == 'today':
            start_date = now.replace(hour=0, minute=0, second=0)
        elif period == 'week':
            start_date = now - timedelta(days=7)
        elif period == 'month':
            start_date = now - timedelta(days=30)
        elif period == 'year':
            start_date = now - timedelta(days=365)
        else:
            start_date = None
        
        # Aggregate sales data
        match_query = {"user_id": self.user_id}
        if start_date:
            match_query["created_at"] = {"$gte": start_date.isoformat()}
        
        pipeline = [
            {"$match": match_query},
            {
                "$group": {
                    "_id": None,
                    "total_sales": {"$sum": "$total_amount"},
                    "total_gst": {"$sum": "$gst_amount"},
                    "invoice_count": {"$sum": 1}
                }
            }
        ]
        
        result = await self.db.invoices.aggregate(pipeline).to_list(1)
        
        if result:
            return {
                "period": period,
                "total_sales": result[0].get("total_sales", 0),
                "total_gst": result[0].get("total_gst", 0),
                "invoice_count": result[0].get("invoice_count", 0)
            }
        else:
            return {
                "period": period,
                "total_sales": 0,
                "total_gst": 0,
                "invoice_count": 0
            }
    
    async def _get_inventory_status(self, args: Dict) -> Dict[str, Any]:
        """Get inventory status"""
        show_low_stock_only = args.get('show_low_stock_only', False)
        
        query = {"user_id": self.user_id}
        
        products = []
        async for product in self.db.products.find(query, {"_id": 0}):
            is_low_stock = product.get('stock_quantity', 0) <= product.get('reorder_level', 10)
            
            if show_low_stock_only and not is_low_stock:
                continue
            
            products.append({
                "product_name": product.get("product_name"),
                "stock_quantity": product.get("stock_quantity", 0),
                "reorder_level": product.get("reorder_level", 10),
                "is_low_stock": is_low_stock
            })
        
        return {
            "total_products": len(products),
            "low_stock_count": sum(1 for p in products if p["is_low_stock"]),
            "products": products
        }
    
    async def _create_invoice(self, args: Dict) -> Dict[str, Any]:
        """Create invoice"""
        # This would integrate with the existing invoice creation logic
        return {
            "message": "Invoice creation via BizBot coming soon",
            "customer_name": args.get("customer_name")
        }
    
    async def _get_pending_payments(self, args: Dict) -> Dict[str, Any]:
        """Get pending payments"""
        query = {
            "user_id": self.user_id,
            "outstanding_amount": {"$gt": 0}
        }
        
        customer_name = args.get('customer_name')
        if customer_name:
            # Find customer first
            customer = await self.db.customers.find_one(
                {"user_id": self.user_id, "name": {"$regex": customer_name, "$options": "i"}},
                {"_id": 0, "id": 1}
            )
            if customer:
                query["customer_id"] = customer["id"]
        
        pending = []
        async for omc in self.db.omc_records.find(query, {"_id": 0}):
            # Get PO details
            po = await self.db.purchase_orders.find_one(
                {"id": omc.get("po_id")},
                {"_id": 0, "buyer_name": 1}
            )
            
            pending.append({
                "omc_id": omc.get("id"),
                "customer_name": po.get("buyer_name") if po else "Unknown",
                "total_amount": omc.get("total_amount", 0),
                "paid_amount": omc.get("paid_amount", 0),
                "outstanding_amount": omc.get("outstanding_amount", 0)
            })
        
        return {
            "pending_count": len(pending),
            "total_outstanding": sum(p["outstanding_amount"] for p in pending),
            "pending_payments": pending
        }
    
    async def _search_data(self, args: Dict) -> Dict[str, Any]:
        """Search across data"""
        entity = args.get('entity')
        query_text = args.get('query', '')
        
        collection_map = {
            "customers": self.db.customers,
            "products": self.db.products,
            "invoices": self.db.invoices,
            "bills": self.db.bills,
            "omc": self.db.omc_records
        }
        
        collection = collection_map.get(entity)
        if not collection:
            return {"error": f"Unknown entity: {entity}"}
        
        # Search query
        search_query = {
            "user_id": self.user_id,
            "$or": [
                {"name": {"$regex": query_text, "$options": "i"}},
                {"product_name": {"$regex": query_text, "$options": "i"}},
                {"customer_name": {"$regex": query_text, "$options": "i"}},
                {"po_number": {"$regex": query_text, "$options": "i"}}
            ]
        }
        
        results = []
        async for doc in collection.find(search_query, {"_id": 0}).limit(10):
            results.append(doc)
        
        return {
            "entity": entity,
            "query": query_text,
            "result_count": len(results),
            "results": results
        }
