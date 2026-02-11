import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { X, Crown, Check, Zap, Loader } from 'lucide-react';
import { Button } from './ui/button';
import { api } from '../contexts/AuthContext';
import { toast } from 'sonner';

const UpgradeModal = ({ isOpen, onClose, feature, currentPlan = 0 }) => {
  const navigate = useNavigate();
  const [processing, setProcessing] = useState(false);

  if (!isOpen) return null;

  const plans = [
    {
      level: 1,
      name: 'Pro Plan',
      price: 999,
      billing: 'per month',
      features: [
        '15 AI uploads per day',
        'OCR extraction for bills, PO, LR, GRN',
        'Advanced analytics',
        'Manual entry always available',
        'Priority email support'
      ],
      color: 'from-blue-500 to-indigo-600',
      badge: 'Most Popular'
    },
    {
      level: 2,
      name: 'Business Plan',
      price: 2499,
      billing: 'per month',
      features: [
        '50 AI uploads per day',
        'OCR extraction for all documents',
        'BizBot AI Assistant 🤖',
        'Advanced analytics',
        'Priority support',
        'Custom branding'
      ],
      color: 'from-purple-500 to-pink-600',
      badge: 'Best Value'
    }
  ];

  const getFeatureName = (feature) => {
    const featureNames = {
      'bill_upload': 'AI Bill Upload',
      'po_upload': 'AI Purchase Order Upload',
      'lr_upload': 'AI Lorry Receipt Upload',
      'grn_upload': 'AI GRN Upload',
      'bizbot_access': 'BizBot AI Assistant',
      'ocr_extraction': 'AI OCR Extraction'
    };
    return featureNames[feature] || 'This Premium Feature';
  };

  const handleUpgrade = async (planLevel) => {
    setProcessing(true);
    
    try {
      // Create Razorpay order
      const orderResponse = await api.post('/subscription/create-order', {
        plan_level: planLevel,
        billing_cycle: 'monthly'
      });

      const plan = plans.find(p => p.level === planLevel);
      
      // Initialize Razorpay checkout
      const options = {
        key: orderResponse.data.key_id,
        amount: orderResponse.data.amount,
        currency: orderResponse.data.currency,
        order_id: orderResponse.data.order_id,
        name: 'Bizupy',
        description: `Upgrade to ${plan.name}`,
        image: '/logo.png', // Add your logo
        handler: async (response) => {
          try {
            // Verify payment
            const formData = new URLSearchParams();
            formData.append('razorpay_payment_id', response.razorpay_payment_id);
            formData.append('razorpay_order_id', response.razorpay_order_id);
            formData.append('razorpay_signature', response.razorpay_signature);
            formData.append('plan_level', planLevel);

            const verifyResponse = await api.post('/subscription/verify-payment', formData, {
              headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
            });

            toast.success('🎉 Plan upgraded successfully! Refreshing...', { duration: 3000 });
            
            // Close modal and reload page to refresh user data
            onClose();
            setTimeout(() => {
              window.location.reload();
            }, 1500);
          } catch (error) {
            console.error('Payment verification failed:', error);
            toast.error('Payment verification failed. Please contact support.');
          }
        },
        prefill: {
          name: '',
          email: '',
          contact: ''
        },
        notes: {
          plan_level: planLevel,
          plan_name: plan.name
        },
        theme: {
          color: '#3b82f6'
        },
        modal: {
          ondismiss: () => {
            setProcessing(false);
            toast.info('Payment cancelled');
          }
        }
      };

      const razorpay = new window.Razorpay(options);
      razorpay.open();
      setProcessing(false);
    } catch (error) {
      console.error('Error creating order:', error);
      const errorMsg = error.response?.data?.detail;
      const message = typeof errorMsg === 'object' ? errorMsg.message : errorMsg;
      toast.error(message || 'Failed to initiate payment. Please try again.');
      setProcessing(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl max-w-5xl w-full max-h-[90vh] overflow-y-auto shadow-2xl">
        {/* Header */}
        <div className="sticky top-0 bg-gradient-to-r from-blue-600 to-indigo-700 text-white p-6 rounded-t-2xl">
          <button
            onClick={onClose}
            disabled={processing}
            className="absolute top-4 right-4 p-2 hover:bg-white/20 rounded-full transition disabled:opacity-50"
          >
            <X className="w-5 h-5" />
          </button>
          <div className="flex items-center gap-3 mb-2">
            <Crown className="w-8 h-8" />
            <h2 className="text-3xl font-bold">Upgrade Required</h2>
          </div>
          <p className="text-blue-100">
            Unlock <span className="font-semibold">{getFeatureName(feature)}</span> and supercharge your workflow with AI
          </p>
        </div>

        {/* Current Plan Notice */}
        <div className="bg-yellow-50 border-l-4 border-yellow-400 p-4 m-6">
          <div className="flex items-start">
            <Zap className="w-5 h-5 text-yellow-600 mr-3 mt-0.5" />
            <div>
              <h3 className="font-semibold text-yellow-900">You're on the Standard Plan</h3>
              <p className="text-sm text-yellow-800">
                Upgrade to Pro or Business plan to access AI-powered features and save hours of manual work.
              </p>
            </div>
          </div>
        </div>

        {/* Plans Grid */}
        <div className="grid md:grid-cols-2 gap-6 p-6">
          {plans.map((plan) => (
            <div
              key={plan.level}
              className="relative bg-white border-2 border-gray-200 rounded-xl p-6 hover:border-blue-500 hover:shadow-xl transition-all"
            >
              {/* Badge */}
              {plan.badge && (
                <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                  <span className={`bg-gradient-to-r ${plan.color} text-white px-4 py-1 rounded-full text-xs font-bold shadow-lg`}>
                    {plan.badge}
                  </span>
                </div>
              )}

              {/* Plan Header */}
              <div className="text-center mb-6 mt-2">
                <h3 className="text-2xl font-bold mb-2">{plan.name}</h3>
                <div className="flex items-baseline justify-center gap-1">
                  <span className="text-4xl font-bold">₹{plan.price}</span>
                  <span className="text-gray-600 text-sm">/{plan.billing}</span>
                </div>
              </div>

              {/* Features */}
              <ul className="space-y-3 mb-6">
                {plan.features.map((feature, index) => (
                  <li key={index} className="flex items-start">
                    <Check className="w-5 h-5 text-green-500 mr-2 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-700">{feature}</span>
                  </li>
                ))}
              </ul>

              {/* CTA Button */}
              <Button
                onClick={() => handleUpgrade(plan.level)}
                disabled={processing}
                className={`w-full bg-gradient-to-r ${plan.color} text-white py-3 rounded-lg font-semibold hover:shadow-lg transition-all transform hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed`}
              >
                {processing ? (
                  <span className="flex items-center justify-center gap-2">
                    <Loader className="w-4 h-4 animate-spin" />
                    Processing...
                  </span>
                ) : (
                  `Upgrade to ${plan.name}`
                )}
              </Button>

              {/* Note */}
              <p className="text-xs text-center text-gray-500 mt-3">
                Cancel anytime • Secure payment via Razorpay
              </p>
            </div>
          ))}
        </div>

        {/* Footer */}
        <div className="bg-gray-50 p-6 rounded-b-2xl border-t">
          <div className="text-center">
            <p className="text-gray-600 mb-2">💳 Secure payment powered by Razorpay</p>
            <p className="text-sm text-gray-500">All plans include manual entry as fallback. No hidden fees.</p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default UpgradeModal;
