import React from 'react';

const BizupyLogo = ({ className = "h-8", showText = true }) => {
  return (
    <div className={`flex items-center gap-2 ${className}`}>
      {/* Professional Bookkeeping/Analytics Logo Icon */}
      <svg
        viewBox="0 0 48 48"
        className="h-full"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        {/* Background with gradient */}
        <defs>
          <linearGradient id="logoGradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" style={{ stopColor: '#3B82F6', stopOpacity: 1 }} />
            <stop offset="100%" style={{ stopColor: '#1D4ED8', stopOpacity: 1 }} />
          </linearGradient>
        </defs>
        
        {/* Main rounded square background */}
        <rect x="4" y="4" width="40" height="40" rx="8" fill="url(#logoGradient)" />
        
        {/* Ledger/Book lines - representing accounting ledger */}
        <line x1="12" y1="16" x2="36" y2="16" stroke="white" strokeWidth="2" strokeLinecap="round" />
        <line x1="12" y1="22" x2="32" y2="22" stroke="white" strokeWidth="2" strokeLinecap="round" opacity="0.8" />
        <line x1="12" y1="28" x2="28" y2="28" stroke="white" strokeWidth="2" strokeLinecap="round" opacity="0.6" />
        
        {/* Rising chart/analytics bars on the right */}
        <rect x="28" y="26" width="3" height="6" rx="1" fill="white" opacity="0.9" />
        <rect x="32" y="22" width="3" height="10" rx="1" fill="white" />
        <rect x="36" y="18" width="3" height="14" rx="1" fill="#60A5FA" />
        
        {/* Small checkmark accent (accounting verification) */}
        <path
          d="M15 32 L18 35 L23 30"
          stroke="#60A5FA"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
      </svg>
      
      {/* Text with professional styling */}
      {showText && (
        <span className="text-2xl font-bold font-manrope bg-gradient-to-r from-blue-600 to-blue-800 bg-clip-text text-transparent">
          Bizupy
        </span>
      )}
    </div>
  );
};

export default BizupyLogo;
