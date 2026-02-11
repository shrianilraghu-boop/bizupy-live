import React, { useState, useEffect, useRef } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Button } from '../components/ui/button';
import { FileText, BookOpen, Receipt, TrendingUp, Check, Upload, Download, BarChart } from 'lucide-react';
import { toast } from 'sonner';
import BizupyLogo from '../components/BizupyLogo';

const LandingPage = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  // If already logged in, redirect to dashboard
  useEffect(() => {
    if (user) {
      navigate('/dashboard');
    }
  }, [user, navigate]);

  const handleLogin = () => {
    navigate('/login');
  };

  const handleSignup = () => {
    navigate('/signup');
  };

  return (
    <div className="min-h-screen bg-white">
      {/* Header */}
      <header className="border-b border-slate-200 bg-white/80 backdrop-blur-md sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <BizupyLogo />
            <div className="flex gap-3">
              <Button 
                variant="outline"
                onClick={handleLogin}
              >
                Login
              </Button>
              <Button 
                data-testid="get-started-btn" 
                onClick={handleSignup} 
                className="bg-primary hover:bg-primary/90"
              >
                Get Started Free
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="py-20 md:py-32">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid md:grid-cols-2 gap-12 items-center">
            <div>
              <h2 className="text-4xl sm:text-5xl lg:text-6xl font-bold font-manrope text-slate-900 tracking-tight leading-tight">
                Smart GST Bill &<br />Business Tracker
              </h2>
              <p className="mt-6 text-lg text-slate-600 leading-relaxed">
                Upload bills, extract data automatically, maintain digital records, and create professional GST-compliant invoices - all in one place.
              </p>
              <div className="mt-8 flex flex-col sm:flex-row gap-4">
                <Button 
                  data-testid="hero-get-started-btn" 
                  size="lg" 
                  onClick={handleSignup} 
                  className="bg-primary hover:bg-primary/90 h-12 px-8"
                >
                  Get Started Free
                </Button>
                <Button 
                  size="lg" 
                  variant="outline"
                  onClick={handleLogin} 
                  className="h-12 px-8"
                >
                  Login
                </Button>
              </div>
              <p className="mt-4 text-sm text-slate-500">
                Free plan: 20 bills/month • No credit card required
              </p>
            </div>
            <div className="relative">
              <img
                src="https://images.pexels.com/photos/7111490/pexels-photo-7111490.jpeg"
                alt="Professional business invoice and accounting"
                className="rounded-lg shadow-xl border border-slate-200 w-full h-auto object-cover"
              />
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-20 bg-surface">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h3 className="text-3xl sm:text-4xl font-bold font-manrope text-slate-900">Everything You Need</h3>
            <p className="mt-4 text-lg text-slate-600">Simple tools for modern Indian businesses</p>
          </div>
          
          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-8">
            <div className="bg-white rounded-lg border border-slate-200 p-6 hover:shadow-md transition-shadow">
              <div className="h-12 w-12 rounded-md bg-primary-100 flex items-center justify-center mb-4">
                <Upload className="h-6 w-6 text-primary" />
              </div>
              <h4 className="text-lg font-semibold font-manrope text-slate-900 mb-2">Bill Upload & OCR</h4>
              <p className="text-slate-600 text-sm leading-relaxed">
                Upload photos or PDFs and extract all GST data automatically with AI-powered OCR
              </p>
            </div>
            
            <div className="bg-white rounded-lg border border-slate-200 p-6 hover:shadow-md transition-shadow">
              <div className="h-12 w-12 rounded-md bg-primary-100 flex items-center justify-center mb-4">
                <BookOpen className="h-6 w-6 text-primary" />
              </div>
              <h4 className="text-lg font-semibold font-manrope text-slate-900 mb-2">Excel-like Ledger</h4>
              <p className="text-slate-600 text-sm leading-relaxed">
                Maintain structured digital records with easy export to Excel/CSV formats
              </p>
            </div>
            
            <div className="bg-white rounded-lg border border-slate-200 p-6 hover:shadow-md transition-shadow">
              <div className="h-12 w-12 rounded-md bg-primary-100 flex items-center justify-center mb-4">
                <Receipt className="h-6 w-6 text-primary" />
              </div>
              <h4 className="text-lg font-semibold font-manrope text-slate-900 mb-2">Professional Invoices</h4>
              <p className="text-slate-600 text-sm leading-relaxed">
                Create and share GST-compliant invoices with automatic calculations
              </p>
            </div>
            
            <div className="bg-white rounded-lg border border-slate-200 p-6 hover:shadow-md transition-shadow">
              <div className="h-12 w-12 rounded-md bg-primary-100 flex items-center justify-center mb-4">
                <BarChart className="h-6 w-6 text-primary" />
              </div>
              <h4 className="text-lg font-semibold font-manrope text-slate-900 mb-2">Reports & Analytics</h4>
              <p className="text-slate-600 text-sm leading-relaxed">
                Track sales, customers, and GST with visual reports and insights
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Pricing Section */}
      <section className="py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h3 className="text-3xl sm:text-4xl font-bold font-manrope text-slate-900">Simple, Transparent Pricing</h3>
            <p className="mt-4 text-lg text-slate-600">Choose the plan that fits your business</p>
          </div>
          
          <div className="grid md:grid-cols-3 gap-8 max-w-5xl mx-auto">
            {/* Free Plan */}
            <div className="bg-white rounded-lg border-2 border-slate-200 p-8">
              <h4 className="text-xl font-bold font-manrope text-slate-900">Free</h4>
              <p className="mt-2 text-sm text-slate-600">Perfect to get started</p>
              <div className="mt-4">
                <span className="text-4xl font-bold font-manrope text-slate-900">₹0</span>
                <span className="text-slate-600">/month</span>
              </div>
              <ul className="mt-6 space-y-3">
                <li className="flex items-start">
                  <Check className="h-5 w-5 text-success mr-2 flex-shrink-0" />
                  <span className="text-sm text-slate-600">20 bill uploads/month</span>
                </li>
                <li className="flex items-start">
                  <Check className="h-5 w-5 text-success mr-2 flex-shrink-0" />
                  <span className="text-sm text-slate-600">Basic OCR extraction</span>
                </li>
                <li className="flex items-start">
                  <Check className="h-5 w-5 text-success mr-2 flex-shrink-0" />
                  <span className="text-sm text-slate-600">Ledger & reports</span>
                </li>
              </ul>
              <Button 
                data-testid="free-plan-btn" 
                className="w-full mt-8" 
                variant="outline" 
                onClick={handleSignup}
              >
                Get Started
              </Button>
            </div>
            
            {/* Pro Plan */}
            <div className="bg-primary rounded-lg border-2 border-primary p-8 relative transform md:scale-105 shadow-lg">
              <div className="absolute top-0 right-0 bg-accent text-white text-xs font-semibold px-3 py-1 rounded-bl-lg rounded-tr-lg">
                POPULAR
              </div>
              <h4 className="text-xl font-bold font-manrope text-white">Pro</h4>
              <p className="mt-2 text-sm text-primary-100">For growing businesses</p>
              <div className="mt-4">
                <span className="text-4xl font-bold font-manrope text-white">₹499</span>
                <span className="text-primary-100">/month</span>
              </div>
              <ul className="mt-6 space-y-3">
                <li className="flex items-start">
                  <Check className="h-5 w-5 text-white mr-2 flex-shrink-0" />
                  <span className="text-sm text-white">Unlimited bill uploads</span>
                </li>
                <li className="flex items-start">
                  <Check className="h-5 w-5 text-white mr-2 flex-shrink-0" />
                  <span className="text-sm text-white">Advanced OCR with AI</span>
                </li>
                <li className="flex items-start">
                  <Check className="h-5 w-5 text-white mr-2 flex-shrink-0" />
                  <span className="text-sm text-white">Export to Excel/CSV</span>
                </li>
                <li className="flex items-start">
                  <Check className="h-5 w-5 text-white mr-2 flex-shrink-0" />
                  <span className="text-sm text-white">Priority support</span>
                </li>
              </ul>
              <Button 
                data-testid="pro-plan-btn" 
                className="w-full mt-8 bg-white text-primary hover:bg-primary-50" 
                onClick={handleSignup}
              >
                Upgrade Now
              </Button>
            </div>
            
            {/* Business Plan */}
            <div className="bg-white rounded-lg border-2 border-slate-200 p-8">
              <h4 className="text-xl font-bold font-manrope text-slate-900">Business</h4>
              <p className="mt-2 text-sm text-slate-600">For established businesses</p>
              <div className="mt-4">
                <span className="text-4xl font-bold font-manrope text-slate-900">₹999</span>
                <span className="text-slate-600">/month</span>
              </div>
              <ul className="mt-6 space-y-3">
                <li className="flex items-start">
                  <Check className="h-5 w-5 text-success mr-2 flex-shrink-0" />
                  <span className="text-sm text-slate-600">Everything in Pro</span>
                </li>
                <li className="flex items-start">
                  <Check className="h-5 w-5 text-success mr-2 flex-shrink-0" />
                  <span className="text-sm text-slate-600">Multi-user access</span>
                </li>
                <li className="flex items-start">
                  <Check className="h-5 w-5 text-success mr-2 flex-shrink-0" />
                  <span className="text-sm text-slate-600">CA export & integration</span>
                </li>
                <li className="flex items-start">
                  <Check className="h-5 w-5 text-success mr-2 flex-shrink-0" />
                  <span className="text-sm text-slate-600">Dedicated support</span>
                </li>
              </ul>
              <Button 
                data-testid="business-plan-btn" 
                className="w-full mt-8 bg-primary hover:bg-primary/90" 
                onClick={handleSignup}
              >
                Contact Sales
              </Button>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200 py-8 bg-surface">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center text-sm text-slate-500">
            <p>© 2025 Bizupy. All rights reserved.</p>
            <p className="mt-2 text-xs">
              Disclaimer: This application assists with record-keeping only and does not replace a Chartered Accountant or legal advice.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default LandingPage;