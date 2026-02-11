import React from 'react';
import { useNavigate } from 'react-router-dom';
import { X, Crown, Check, Zap } from 'lucide-react';
import { Button } from './ui/button';

const UpgradeModal = ({ isOpen, onClose, feature, currentPlan = 0 }) => {
  const navigate = useNavigate();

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

  const handleUpgrade = (planLevel) => {
    // Close modal and navigate to Settings page where payment is handled
    onClose();
    navigate('/settings', { state: { showUpgrade: true, selectedPlan: planLevel } });
  };

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl max-w-5xl w-full max-h-[90vh] overflow-y-auto shadow-2xl">
        {/* Header */}
        <div className="sticky top-0 bg-gradient-to-r from-blue-600 to-indigo-700 text-white p-6 rounded-t-2xl">
          <button
            onClick={onClose}
            className="absolute top-4 right-4 p-2 hover:bg-white/20 rounded-full transition"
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
                className={`w-full bg-gradient-to-r ${plan.color} text-white py-3 rounded-lg font-semibold hover:shadow-lg transition-all transform hover:scale-105`}
              >
                Upgrade to {plan.name}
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
