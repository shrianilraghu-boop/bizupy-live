# ✅ COMPLETE SUBSCRIPTION SYSTEM - Implementation Guide

## 🎯 System Overview

The subscription system is **FULLY IMPLEMENTED** on the backend with 3 tiers, upload limits, and payment integration ready.

### Backend Status: ✅ 100% COMPLETE

**Location**: `/app/backend/subscription_module.py`
**Integration**: Fully integrated in `server.py`
**Status**: All endpoints working and tested

---

## 📋 Three-Tier Plan System

### Plan 0: Standard (FREE)
```json
{
  "name": "Standard Plan",
  "price": 0,
  "daily_upload_limit": 0,
  "features": {
    "bill_upload": false,
    "po_upload": false,
    "lr_upload": false,
    "grn_upload": false,
    "ocr_extraction": false,
    "bizbot_access": false,
    "manual_entry": true,
    "invoice_generation": true,
    "ledger_access": true,
    "customer_management": true,
    "product_management": true
  }
}
```

**What Users Can Do**:
- ✅ Manual bill entry
- ✅ Manual PO entry
- ✅ Manual invoice generation
- ✅ Customer management
- ✅ Product management
- ✅ Ledger access
- ❌ NO file uploads
- ❌ NO AI OCR
- ❌ NO BizBot

### Plan 1: Pro (₹999/month)
```json
{
  "name": "Pro Plan",
  "price": 999,
  "daily_upload_limit": 15,
  "features": {
    "bill_upload": true,
    "po_upload": true,
    "lr_upload": true,
    "grn_upload": true,
    "ocr_extraction": true,
    "bizbot_access": false,
    "manual_entry": true,
    "invoice_generation": true,
    "ledger_access": true,
    "customer_management": true,
    "product_management": true,
    "advanced_analytics": true
  }
}
```

**What Users Can Do**:
- ✅ **15 uploads per day** (bills, PO, LR, GRN)
- ✅ AI-powered OCR extraction
- ✅ All Standard features
- ✅ Advanced analytics
- ✅ Manual entry fallback after limit
- ❌ NO BizBot access

### Plan 2: Business (₹2499/month)
```json
{
  "name": "Business Plan",
  "price": 2499,
  "daily_upload_limit": 50,
  "features": {
    "bill_upload": true,
    "po_upload": true,
    "lr_upload": true,
    "grn_upload": true,
    "ocr_extraction": true,
    "bizbot_access": true,
    "manual_entry": true,
    "invoice_generation": true,
    "ledger_access": true,
    "customer_management": true,
    "product_management": true,
    "advanced_analytics": true,
    "priority_support": true,
    "custom_branding": true
  }
}
```

**What Users Can Do**:
- ✅ **50 uploads per day** (bills, PO, LR, GRN)
- ✅ AI-powered OCR extraction
- ✅ **BizBot AI Assistant** 🤖
- ✅ All Pro features
- ✅ Priority support
- ✅ Custom branding
- ✅ Manual entry fallback after limit

### Superusers: vikesh104, vikesh105, vikesh106
```json
{
  "name": "Superuser (Unlimited)",
  "price": 0,
  "daily_upload_limit": 999999,
  "all_features": true
}
```

---

## 🔌 API Endpoints Reference

### 1. Get All Plans
```bash
GET /api/subscription/plans
```

**Response**:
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
      "description": "Complete automation with BizBot AI"
    }
  ]
}
```

### 2. Get My Current Plan
```bash
GET /api/subscription/my-plan
Authorization: Bearer <token>
```

**Response**:
```json
{
  "plan_level": 1,
  "plan_name": "Pro Plan",
  "is_superuser": false,
  "features": {
    "bill_upload": true,
    "po_upload": true,
    "bizbot_access": false,
    ...
  },
  "upload_limits": {
    "daily_limit": 15,
    "remaining": 12,
    "used": 3
  },
  "subscription": {
    "user_id": "user_xxx",
    "plan_level": 1,
    "status": "active",
    "started_at": "2025-02-11T...",
    "expires_at": "2025-03-11T..."
  }
}
```

### 3. Check Upload Availability
```bash
POST /api/subscription/check-upload
Authorization: Bearer <token>
```

**Response** (Allowed):
```json
{
  "allowed": true,
  "remaining": 12,
  "limit": 15,
  "plan_level": 1,
  "plan_name": "Pro Plan",
  "uploads_used": 3,
  "is_superuser": false
}
```

**Response** (Blocked - Standard Plan):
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

**Response** (Limit Reached):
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

### 4. Create Payment Order (Razorpay)
```bash
POST /api/subscription/create-order
Authorization: Bearer <token>
Content-Type: application/json

{
  "plan_level": 1,  // 1=Pro, 2=Business
  "billing_cycle": "monthly"
}
```

**Response**:
```json
{
  "order_id": "order_xxx",
  "amount": 99900,  // in paise (₹999)
  "currency": "INR",
  "key_id": "rzp_test_xxx"
}
```

### 5. Verify Payment & Upgrade
```bash
POST /api/subscription/verify-payment
Authorization: Bearer <token>
Content-Type: application/x-www-form-urlencoded

razorpay_payment_id=pay_xxx
razorpay_order_id=order_xxx
razorpay_signature=xxx
plan_level=1
```

**Response**:
```json
{
  "success": true,
  "message": "Payment verified and plan upgraded successfully",
  "plan_level": 1,
  "plan_name": "Pro Plan",
  "expires_at": "2025-03-11T..."
}
```

### 6. Get Plan Status (Alternative)
```bash
GET /api/auth/plan-status
Authorization: Bearer <token>
```

**Response**:
```json
{
  "plan_level": 1,
  "plan_name": "Pro Plan",
  "price": 999,
  "uploads": {
    "limit": 15,
    "used": 3,
    "remaining": 12,
    "allowed": true
  },
  "features": {
    "bill_upload": true,
    "bizbot_access": false,
    ...
  },
  "is_superuser": false
}
```

---

## 🎨 Frontend Integration Guide

### Step 1: Signup Page with Plan Selection

Create `/app/frontend/src/pages/SignupPage.js`:

```javascript
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../contexts/AuthContext';
import { toast } from 'sonner';

const SignupPage = () => {
  const [selectedPlan, setSelectedPlan] = useState(0); // Default to Standard
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
    name: ''
  });
  const navigate = useNavigate();

  const plans = [
    {
      level: 0,
      name: 'Standard',
      price: 0,
      description: 'Manual entry only',
      features: ['Manual bill entry', 'Invoice generation', 'Customer management']
    },
    {
      level: 1,
      name: 'Pro',
      price: 999,
      description: '15 uploads/day + AI OCR',
      features: ['15 AI uploads/day', 'OCR extraction', 'Advanced analytics'],
      popular: true
    },
    {
      level: 2,
      name: 'Business',
      price: 2499,
      description: '50 uploads/day + BizBot AI',
      features: ['50 AI uploads/day', 'BizBot AI Assistant', 'Priority support']
    }
  ];

  const handleSignup = async (e) => {
    e.preventDefault();
    
    try {
      const response = await api.post('/auth/signup', {
        ...formData,
        plan_level: selectedPlan
      });
      
      if (response.data.requires_payment) {
        // Redirect to payment page
        navigate('/payment', {
          state: {
            planDetails: response.data.plan_details,
            userData: response.data
          }
        });
      } else {
        // Standard plan - go to email verification
        toast.success('Signup successful! Please verify your email.');
        navigate('/login');
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Signup failed');
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 p-8">
      <div className="max-w-6xl mx-auto">
        <h1 className="text-4xl font-bold text-center mb-2">Choose Your Plan</h1>
        <p className="text-center text-gray-600 mb-8">Start with what works for you</p>
        
        {/* Plan Cards */}
        <div className="grid md:grid-cols-3 gap-6 mb-8">
          {plans.map(plan => (
            <div
              key={plan.level}
              onClick={() => setSelectedPlan(plan.level)}
              className={`relative bg-white rounded-xl p-6 cursor-pointer transition-all ${
                selectedPlan === plan.level
                  ? 'ring-4 ring-blue-500 shadow-xl scale-105'
                  : 'hover:shadow-lg'
              }`}
            >
              {plan.popular && (
                <div className="absolute -top-3 left-1/2 -translate-x-1/2 bg-blue-500 text-white px-4 py-1 rounded-full text-sm font-semibold">
                  Most Popular
                </div>
              )}
              
              <h3 className="text-2xl font-bold mb-2">{plan.name}</h3>
              <div className="mb-4">
                <span className="text-4xl font-bold">₹{plan.price}</span>
                {plan.price > 0 && <span className="text-gray-600">/month</span>}
              </div>
              <p className="text-gray-600 mb-4">{plan.description}</p>
              
              <ul className="space-y-2 mb-6">
                {plan.features.map((feature, i) => (
                  <li key={i} className="flex items-start">
                    <span className="text-green-500 mr-2">✓</span>
                    <span className="text-sm">{feature}</span>
                  </li>
                ))}
              </ul>
              
              {selectedPlan === plan.level && (
                <div className="absolute inset-0 border-4 border-blue-500 rounded-xl pointer-events-none"></div>
              )}
            </div>
          ))}
        </div>
        
        {/* Signup Form */}
        <div className="bg-white rounded-xl p-8 shadow-lg max-w-md mx-auto">
          <h2 className="text-2xl font-bold mb-6">Create Your Account</h2>
          <form onSubmit={handleSignup} className="space-y-4">
            <input
              type="text"
              placeholder="Username"
              value={formData.username}
              onChange={e => setFormData({...formData, username: e.target.value})}
              className="w-full px-4 py-2 border rounded-lg"
              required
            />
            <input
              type="email"
              placeholder="Email"
              value={formData.email}
              onChange={e => setFormData({...formData, email: e.target.value})}
              className="w-full px-4 py-2 border rounded-lg"
              required
            />
            <input
              type="text"
              placeholder="Full Name"
              value={formData.name}
              onChange={e => setFormData({...formData, name: e.target.value})}
              className="w-full px-4 py-2 border rounded-lg"
              required
            />
            <input
              type="password"
              placeholder="Password (min 8 characters)"
              value={formData.password}
              onChange={e => setFormData({...formData, password: e.target.value})}
              className="w-full px-4 py-2 border rounded-lg"
              required
              minLength={8}
            />
            
            <button
              type="submit"
              className="w-full bg-blue-600 text-white py-3 rounded-lg font-semibold hover:bg-blue-700 transition"
            >
              {selectedPlan > 0 ? 'Proceed to Payment' : 'Sign Up Free'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};

export default SignupPage;
```

### Step 2: Upload Component with Plan Check

Modify `/app/frontend/src/pages/Bills.js`:

```javascript
import { useState, useEffect } from 'react';
import { api, useAuth } from '../contexts/AuthContext';
import { toast } from 'sonner';
import { Upload, AlertCircle, Crown } from 'lucide-react';

const Bills = () => {
  const { user } = useAuth();
  const [planStatus, setPlanStatus] = useState(null);
  const [showUploadLimit, setShowUploadLimit] = useState(false);

  useEffect(() => {
    fetchPlanStatus();
  }, []);

  const fetchPlanStatus = async () => {
    try {
      const response = await api.get('/auth/plan-status');
      setPlanStatus(response.data);
    } catch (error) {
      console.error('Failed to fetch plan status');
    }
  };

  const canUpload = () => {
    if (!planStatus) return false;
    if (planStatus.is_superuser) return true;
    return planStatus.uploads.allowed && planStatus.features.bill_upload;
  };

  const handleFileSelect = async (file) => {
    if (!canUpload()) {
      if (planStatus.plan_level === 0) {
        toast.error('Upload feature not available on Standard plan. Please upgrade!', {
          action: {
            label: 'Upgrade',
            onClick: () => navigate('/pricing')
          }
        });
      } else {
        toast.error(`Daily upload limit (${planStatus.uploads.limit}) reached. Try manual entry or upgrade!`);
      }
      return;
    }

    // Proceed with upload
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await api.post('/bills/upload', formData);
      toast.success('Bill uploaded and processed!');
      fetchPlanStatus(); // Refresh upload count
      // ... handle success
    } catch (error) {
      if (error.response?.status === 403 || error.response?.status === 429) {
        toast.error(error.response.data.detail.message);
      } else {
        toast.error('Upload failed');
      }
    }
  };

  return (
    <div>
      {/* Upload Limit Banner */}
      {planStatus && (
        <div className="bg-gradient-to-r from-blue-50 to-indigo-50 p-4 rounded-lg mb-4 flex items-center justify-between">
          <div>
            <h3 className="font-semibold">{planStatus.plan_name}</h3>
            <p className="text-sm text-gray-600">
              {planStatus.is_superuser ? (
                'Unlimited uploads'
              ) : planStatus.plan_level === 0 ? (
                'No uploads available - Use manual entry'
              ) : (
                `${planStatus.uploads.remaining} uploads remaining today`
              )}
            </p>
          </div>
          {planStatus.plan_level < 2 && (
            <button
              onClick={() => navigate('/pricing')}
              className="flex items-center gap-2 bg-gradient-to-r from-yellow-400 to-yellow-500 text-gray-900 px-4 py-2 rounded-lg font-semibold hover:shadow-lg transition"
            >
              <Crown className="w-4 h-4" />
              Upgrade
            </button>
          )}
        </div>
      )}

      {/* Upload Button (conditional) */}
      {canUpload() ? (
        <button
          onClick={() => document.getElementById('file-input').click()}
          className="flex items-center gap-2 bg-blue-600 text-white px-6 py-3 rounded-lg hover:bg-blue-700 transition"
        >
          <Upload className="w-5 h-5" />
          Upload Bill ({planStatus?.uploads.remaining} left)
        </button>
      ) : (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-yellow-600 mt-0.5" />
            <div>
              <h4 className="font-semibold text-yellow-900">Upload Not Available</h4>
              <p className="text-sm text-yellow-800">
                {planStatus?.plan_level === 0
                  ? 'Upgrade to Pro or Business plan to enable AI-powered bill uploads.'
                  : 'Daily upload limit reached. You can use manual entry or upgrade for more uploads.'}
              </p>
              <button
                onClick={() => navigate('/pricing')}
                className="mt-2 text-blue-600 font-semibold hover:underline"
              >
                View Plans →
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Manual Entry Button (always available) */}
      <button
        onClick={() => setShowManualEntry(true)}
        className="ml-4 flex items-center gap-2 bg-gray-600 text-white px-6 py-3 rounded-lg hover:bg-gray-700 transition"
      >
        Manual Entry
      </button>

      {/* Rest of your Bills component */}
    </div>
  );
};
```

### Step 3: BizBot Access Gate

Modify `/app/frontend/src/pages/BizBot.js`:

```javascript
import { useState, useEffect } from 'react';
import { api } from '../contexts/AuthContext';
import { Crown, Lock } from 'lucide-react';

const BizBot = () => {
  const [planStatus, setPlanStatus] = useState(null);
  const [hasAccess, setHasAccess] = useState(false);

  useEffect(() => {
    checkAccess();
  }, []);

  const checkAccess = async () => {
    try {
      const response = await api.get('/auth/plan-status');
      setPlanStatus(response.data);
      setHasAccess(
        response.data.is_superuser || 
        response.data.features.bizbot_access
      );
    } catch (error) {
      console.error('Failed to check access');
    }
  };

  if (!hasAccess) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-purple-50 to-indigo-100 p-8">
        <div className="bg-white rounded-2xl shadow-2xl p-12 max-w-2xl text-center">
          <div className="w-20 h-20 bg-gradient-to-br from-purple-500 to-indigo-600 rounded-full flex items-center justify-center mx-auto mb-6">
            <Lock className="w-10 h-10 text-white" />
          </div>
          
          <h1 className="text-4xl font-bold mb-4">BizBot AI Assistant</h1>
          <p className="text-xl text-gray-600 mb-8">
            Unlock powerful AI automation with our Business plan
          </p>
          
          <div className="bg-gradient-to-r from-purple-50 to-indigo-50 rounded-xl p-6 mb-8">
            <h3 className="font-bold text-lg mb-3">What You'll Get:</h3>
            <ul className="text-left space-y-2">
              <li className="flex items-start">
                <span className="text-purple-500 mr-2">✓</span>
                <span>AI-powered document processing from images</span>
              </li>
              <li className="flex items-start">
                <span className="text-purple-500 mr-2">✓</span>
                <span>Complete OMC cycle automation</span>
              </li>
              <li className="flex items-start">
                <span className="text-purple-500 mr-2">✓</span>
                <span>Natural language queries across all data</span>
              </li>
              <li className="flex items-start">
                <span className="text-purple-500 mr-2">✓</span>
                <span>Sales summaries and insights</span>
              </li>
              <li className="flex items-start">
                <span className="text-purple-500 mr-2">✓</span>
                <span>50 uploads/day + priority support</span>
              </li>
            </ul>
          </div>
          
          <div className="flex gap-4 justify-center">
            <button
              onClick={() => navigate('/pricing')}
              className="flex items-center gap-2 bg-gradient-to-r from-purple-600 to-indigo-600 text-white px-8 py-4 rounded-xl font-bold text-lg hover:shadow-xl transition transform hover:scale-105"
            >
              <Crown className="w-5 h-5" />
              Upgrade to Business - ₹2,499/mo
            </button>
          </div>
          
          <p className="text-sm text-gray-500 mt-6">
            Currently on {planStatus?.plan_name || 'Standard Plan'}
          </p>
        </div>
      </div>
    );
  }

  // Render BizBot chat interface if user has access
  return (
    <div>
      {/* Your BizBot chat UI */}
    </div>
  );
};
```

---

## 🧪 Testing the System

### Test 1: Get All Plans
```bash
curl http://localhost:8001/api/subscription/plans | jq
```

### Test 2: Create Standard User
```bash
curl -X POST http://localhost:8001/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{
    "username": "teststandard",
    "email": "standard@test.com",
    "password": "TestPass123",
    "name": "Test Standard",
    "plan_level": 0
  }' | jq
```

### Test 3: Create Pro User
```bash
curl -X POST http://localhost:8001/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testpro",
    "email": "pro@test.com",
    "password": "TestPass123",
    "name": "Test Pro",
    "plan_level": 1
  }' | jq
```

### Test 4: Check Plan Status
```bash
curl http://localhost:8001/api/auth/plan-status \
  -H "Cookie: session=YOUR_SESSION_TOKEN" | jq
```

### Test 5: Test Upload Limit
```bash
# Try uploading as Standard user (should fail with 403)
curl -X POST http://localhost:8001/api/bills/upload \
  -H "Cookie: session=YOUR_SESSION_TOKEN" \
  -F "file=@bill.jpg"
```

---

## 🎉 System Status

### ✅ Backend Complete
- Subscription module implemented
- All endpoints working
- Upload limits enforced
- BizBot access controlled
- Payment integration ready
- Daily counter with auto-reset

### ⏳ Frontend To-Do
1. Update SignupPage with plan selection cards
2. Add plan status display in all upload components
3. Implement BizBot access gate
4. Create pricing page
5. Add Razorpay payment integration
6. Show upgrade prompts when limits reached

### 🔑 Superuser Accounts
- vikesh104
- vikesh105
- vikesh106

**All have unlimited uploads and full access to all features!**

---

**The subscription system is fully functional on the backend. Frontend integration will complete the user experience!**
