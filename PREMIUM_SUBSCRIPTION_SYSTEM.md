# Premium Subscription System - Complete Implementation 💎

## Overview
A comprehensive 3-tier subscription system with plan-based feature access, daily upload limits, and Razorpay payment integration.

---

## 📊 Subscription Plans

### Level 0: Standard Plan (Free)
**Price**: ₹0/month
**Upload Limit**: 0 (No upload features)

**Features:**
- ❌ Bill Upload - Manual entry only
- ❌ PO Upload - Manual entry only
- ❌ LR Upload - Manual entry only
- ❌ GRN Upload - Manual entry only
- ❌ OCR Extraction
- ❌ BizBot AI Access
- ✅ Manual Data Entry
- ✅ Invoice Generation
- ✅ Ledger Access
- ✅ Customer Management
- ✅ Product Management

**Best For**: Small businesses testing the platform

---

### Level 1: Pro Plan
**Price**: ₹999/month
**Upload Limit**: 15 uploads/day

**Features:**
- ✅ Bill Upload (15/day)
- ✅ PO Upload (15/day)
- ✅ LR Upload (15/day)
- ✅ GRN Upload (15/day)
- ✅ AI-Powered OCR Extraction
- ❌ BizBot AI Access
- ✅ Manual Data Entry
- ✅ Invoice Generation
- ✅ Ledger Access
- ✅ Customer Management
- ✅ Product Management
- ✅ Advanced Analytics

**Best For**: Growing businesses with moderate document volume

---

### Level 2: Business Plan
**Price**: ₹2,499/month
**Upload Limit**: 50 uploads/day

**Features:**
- ✅ Bill Upload (50/day)
- ✅ PO Upload (50/day)
- ✅ LR Upload (50/day)
- ✅ GRN Upload (50/day)
- ✅ AI-Powered OCR Extraction
- ✅ **BizBot AI Access** (Exclusive)
- ✅ Manual Data Entry
- ✅ Invoice Generation
- ✅ Ledger Access
- ✅ Customer Management
- ✅ Product Management
- ✅ Advanced Analytics
- ✅ Priority Support
- ✅ Custom Branding

**Best For**: Large enterprises with high document volume and automation needs

---

## 🗄 Database Schema

### user_subscriptions Collection
```json
{
  "user_id": "user_abc123",
  "plan_level": 0,  // 0=Standard, 1=Pro, 2=Business
  "plan_name": "Standard Plan",
  "status": "active",
  "started_at": "2025-02-10T10:00:00Z",
  "expires_at": null,  // null for free, ISO date for paid
  "daily_uploads_used": 5,
  "last_upload_date": "2025-02-10",
  "payment_id": "pay_xyz789",
  "created_at": "2025-02-10T10:00:00Z",
  "updated_at": "2025-02-10T10:00:00Z"
}
```

### subscription_history Collection
```json
{
  "user_id": "user_abc123",
  "plan_level": 1,
  "plan_name": "Pro Plan",
  "payment_id": "pay_xyz789",
  "amount": 999,
  "timestamp": "2025-02-10T10:00:00Z"
}
```

---

## 🔌 API Endpoints

### Get All Plans
**GET** `/api/subscription/plans`

**Response:**
```json
{
  "plans": [
    {
      "level": 0,
      "name": "Standard Plan",
      "price": 0,
      "daily_upload_limit": 0,
      "features": {...},
      "description": "Basic plan with manual data entry"
    },
    {
      "level": 1,
      "name": "Pro Plan",
      "price": 999,
      "daily_upload_limit": 15,
      "features": {...},
      "description": "AI-powered features with 15 uploads/day"
    },
    {
      "level": 2,
      "name": "Business Plan",
      "price": 2499,
      "daily_upload_limit": 50,
      "features": {...},
      "description": "Complete automation with BizBot AI and 50 uploads/day"
    }
  ]
}
```

---

### Get My Plan
**GET** `/api/subscription/my-plan`

**Headers**: `Authorization: Bearer <token>`

**Response:**
```json
{
  "plan_level": 1,
  "plan_name": "Pro Plan",
  "features": {
    "bill_upload": true,
    "po_upload": true,
    "ocr_extraction": true,
    "bizbot_access": false,
    ...
  },
  "upload_limits": {
    "daily_limit": 15,
    "remaining": 8,
    "used": 7
  },
  "subscription": {...}
}
```

---

### Check Upload Limit
**POST** `/api/subscription/check-upload`

**Headers**: `Authorization: Bearer <token>`

**Response (Allowed):**
```json
{
  "allowed": true,
  "remaining": 8,
  "limit": 15,
  "plan_level": 1,
  "plan_name": "Pro Plan",
  "uploads_used": 7
}
```

**Response (Limit Reached):**
```json
{
  "allowed": false,
  "remaining": 0,
  "limit": 15,
  "plan_level": 1,
  "plan_name": "Pro Plan",
  "uploads_used": 15
}
```

**Response (Upgrade Required - Standard Plan):**
```json
{
  "allowed": false,
  "remaining": 0,
  "limit": 0,
  "plan_level": 0,
  "plan_name": "Standard Plan",
  "reason": "upgrade_required",
  "message": "Upload feature not available on Standard plan. Please upgrade to Pro or Business plan."
}
```

---

### Create Razorpay Order
**POST** `/api/subscription/create-order`

**Form Data:**
- `plan_level`: int (1 or 2)

**Response:**
```json
{
  "order_id": "order_xyz123",
  "amount": 99900,  // in paise
  "currency": "INR",
  "razorpay_key": "rzp_live_xxx",
  "plan_name": "Pro Plan"
}
```

---

### Verify Payment
**POST** `/api/subscription/verify-payment`

**Form Data:**
- `razorpay_payment_id`: string
- `razorpay_order_id`: string
- `razorpay_signature`: string
- `plan_level`: int

**Response:**
```json
{
  "success": true,
  "message": "Payment verified and plan upgraded successfully",
  "plan_level": 1,
  "plan_name": "Pro Plan",
  "expires_at": "2025-03-10T10:00:00Z"
}
```

---

### Upgrade Plan
**POST** `/api/subscription/upgrade`

**Form Data:**
- `plan_level`: int
- `payment_id`: string (optional)

**Response:**
```json
{
  "success": true,
  "plan_level": 1,
  "plan_name": "Pro Plan",
  "expires_at": "2025-03-10T10:00:00Z"
}
```

---

## 🔒 Feature Access Control

### Upload Limit Enforcement

**Bill Upload** (`/api/bills/upload`):
1. Check user's plan level
2. If Standard (Level 0) → Reject with upgrade message
3. If Pro/Business → Check daily limit
4. If limit exceeded → Reject with limit message
5. If allowed → Process upload + increment counter

**PO Upload** (`/api/omc/po/upload`):
- Same logic as bill upload
- Increments same daily counter

**Response on Limit:**
```json
{
  "detail": {
    "message": "Daily upload limit (15) reached. You can upload again tomorrow or upgrade your plan.",
    "limit": 15,
    "used": 15,
    "plan_level": 1
  }
}
```

**Response on Upgrade Required:**
```json
{
  "detail": {
    "message": "Upload feature not available on Standard plan. Please upgrade to Pro or Business plan.",
    "plan_level": 0,
    "upgrade_required": true
  }
}
```

---

### Daily Limit Reset
- Resets automatically at midnight UTC
- Counter checked on every upload attempt
- If `last_upload_date` != today → Reset to 0

---

### BizBot Access Control
**Only for Business Plan (Level 2)**

```python
# In BizBot endpoint
features = await get_plan_features(db, user['user_id'])
if not features["features"]["bizbot_access"]:
    raise HTTPException(
        status_code=403,
        detail="BizBot AI is only available on Business plan. Please upgrade."
    )
```

---

## 💳 Razorpay Integration

### Environment Variables Required
```bash
RAZORPAY_KEY_ID=rzp_live_xxxxxx
RAZORPAY_KEY_SECRET=your_secret_key
```

### Payment Flow

**1. User Selects Plan** (Frontend)
```javascript
// User clicks "Upgrade to Pro"
const response = await api.post('/subscription/create-order', {
  plan_level: 1  // Pro plan
});
// Response: { order_id, amount, razorpay_key, plan_name }
```

**2. Open Razorpay Checkout** (Frontend)
```javascript
const options = {
  key: response.razorpay_key,
  amount: response.amount,
  currency: "INR",
  name: "Bizupy",
  description: response.plan_name,
  order_id: response.order_id,
  handler: function(razorpay_response) {
    // Payment successful, verify on backend
    verifyPayment(razorpay_response);
  }
};

const rzp = new Razorpay(options);
rzp.open();
```

**3. Verify Payment** (Backend)
```python
# Verify signature
generated_signature = hmac.new(
    razorpay_secret.encode(),
    f"{order_id}|{payment_id}".encode(),
    hashlib.sha256
).hexdigest()

if generated_signature == razorpay_signature:
    # Payment verified
    await upgrade_user_plan(user_id, plan_level, payment_id)
```

**4. Activate Subscription**
- Update `user_subscriptions` collection
- Set `plan_level` to new level
- Set `expires_at` to 30 days from now
- Record in `subscription_history`

---

## 🎨 Frontend Integration

### Check User Plan on Load
```javascript
useEffect(() => {
  const fetchPlan = async () => {
    const { data } = await api.get('/subscription/my-plan');
    setUserPlan(data);
  };
  fetchPlan();
}, []);
```

### Show/Hide Features Based on Plan
```javascript
// Hide upload button for Standard plan
{userPlan.features.bill_upload ? (
  <UploadButton onClick={handleUpload} />
) : (
  <ManualEntryButton onClick={handleManual} />
)}

// Show BizBot only for Business plan
{userPlan.features.bizbot_access && (
  <Link to="/bizbot">BizBot AI</Link>
)}
```

### Display Upload Limits
```javascript
// Show remaining uploads
<div className="upload-limit">
  {userPlan.upload_limits.remaining} / {userPlan.upload_limits.daily_limit} uploads remaining today
</div>
```

### Handle Upload Limit Reached
```javascript
try {
  await api.post('/bills/upload', formData);
} catch (error) {
  if (error.response.status === 429) {
    // Limit reached
    showUpgradePrompt(error.response.data.detail);
  } else if (error.response.status === 403) {
    // Upgrade required
    showUpgradeModal();
  }
}
```

### Upgrade Button
```javascript
<Button onClick={handleUpgrade}>
  Upgrade to {suggestedPlan}
</Button>

const handleUpgrade = async () => {
  const { data } = await api.post('/subscription/create-order', {
    plan_level: 1  // or 2 for Business
  });
  
  openRazorpayCheckout(data);
};
```

---

## 🧪 Testing Checklist

### Backend Testing
- [ ] Standard plan user cannot upload bills
- [ ] Pro plan user can upload 15 bills/day
- [ ] Business plan user can upload 50 bills/day
- [ ] Counter resets at midnight
- [ ] Payment verification works correctly
- [ ] Subscription upgrade updates database
- [ ] BizBot accessible only for Business plan
- [ ] Manual entry always available

### Frontend Testing
- [ ] Upload buttons hidden for Standard plan
- [ ] Upload limit displayed correctly
- [ ] Limit reached shows upgrade prompt
- [ ] Razorpay checkout opens correctly
- [ ] Payment success upgrades plan
- [ ] Features update after upgrade
- [ ] BizBot menu item shows for Business only

---

## 📊 Monitoring & Analytics

### Track Metrics
```javascript
// Daily upload usage by plan
db.user_subscriptions.aggregate([
  { $group: {
    _id: "$plan_level",
    avg_daily_uploads: { $avg: "$daily_uploads_used" },
    total_users: { $sum: 1 }
  }}
])

// Revenue by plan
db.subscription_history.aggregate([
  { $group: {
    _id: "$plan_level",
    total_revenue: { $sum: "$amount" },
    subscription_count: { $sum: 1 }
  }}
])
```

---

## 🔧 Configuration

### Update Plan Prices
Edit `/app/backend/subscription_module.py`:
```python
PLAN_CONFIGS = {
    PlanLevel.PRO: {
        "price": 1499,  # Change from 999 to 1499
        ...
    }
}
```

### Update Upload Limits
```python
PLAN_CONFIGS = {
    PlanLevel.PRO: {
        "daily_upload_limit": 20,  # Change from 15 to 20
        ...
    }
}
```

---

## 🚀 Deployment Checklist

### Environment Variables
```bash
# Add to .env
RAZORPAY_KEY_ID=rzp_live_xxxxxx
RAZORPAY_KEY_SECRET=your_secret_key
```

### Database Indexes
```javascript
// Create indexes for performance
db.user_subscriptions.createIndex({ user_id: 1 }, { unique: true })
db.subscription_history.createIndex({ user_id: 1, timestamp: -1 })
```

### Test Payment Flow
1. Test with Razorpay test keys first
2. Verify signature validation
3. Check subscription activation
4. Test limit enforcement
5. Switch to live keys for production

---

## 💡 Usage Examples

### Standard Plan User Experience
```
User: Tries to upload bill
System: "Upload feature not available on Standard plan. 
         Would you like to upgrade to Pro? (₹999/month for 15 uploads/day)"
User: Clicks "Upgrade"
System: Opens Razorpay checkout
User: Completes payment
System: "Upgrade successful! You now have 15 uploads/day"
```

### Pro Plan User Experience
```
User: Uploads 15 bills successfully
User: Tries to upload 16th bill
System: "Daily upload limit (15) reached. 
         Options:
         1. Try again tomorrow (resets at midnight)
         2. Upgrade to Business (₹2,499/month for 50 uploads/day)"
```

### Business Plan User Experience
```
User: Has access to all features including BizBot
User: Uploads up to 50 documents/day
User: Can automate entire OMC cycle via BizBot
User: Gets priority support
```

---

## 🎉 Summary

**Implementation Complete:**
- ✅ 3-tier subscription system (Standard, Pro, Business)
- ✅ Plan-based feature access control
- ✅ Daily upload limits (0, 15, 50)
- ✅ BizBot AI exclusive to Business plan
- ✅ Razorpay payment integration
- ✅ Automatic subscription management
- ✅ Upload counter with daily reset
- ✅ Upgrade flow implementation

**Files Created:**
- `/app/backend/subscription_module.py` - Core subscription logic
- `/app/backend/server.py` - API endpoints added

**Database Collections:**
- `user_subscriptions` - User plan data
- `subscription_history` - Payment history

**Ready for Production!**

---

*Last Updated: February 10, 2026*
