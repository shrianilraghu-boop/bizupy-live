import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Alert, AlertDescription } from '../components/ui/alert';
import { toast } from 'sonner';
import axios from 'axios';
import { Loader2, Shield, Smartphone, Copy, Check } from 'lucide-react';

const API_BASE = process.env.REACT_APP_BACKEND_URL || 'http://localhost:3000';
const API = `${API_BASE}/api`;

export default function Setup2FAPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { setUser } = useAuth();
  const [qrCode, setQrCode] = useState('');
  const [secret, setSecret] = useState('');
  const [twoFACode, setTwoFACode] = useState('');
  const [loading, setLoading] = useState(true);
  const [verifying, setVerifying] = useState(false);
  const [error, setError] = useState('');
  const [copied, setCopied] = useState(false);
  const sessionToken = location.state?.session_token;

  useEffect(() => {
    if (!sessionToken) {
      navigate('/login');
      return;
    }
    fetchQRCode();
  }, [sessionToken]);

  const fetchQRCode = async () => {
    try {
      const response = await axios.get(`${API}/auth/2fa-qr`, {
        params: { session_token: sessionToken }
      });
      setQrCode(response.data.qr_code);
      setSecret(response.data.secret);
    } catch (err) {
      setError('Failed to generate 2FA setup. Please try logging in again.');
      toast.error('Failed to load 2FA setup');
    } finally {
      setLoading(false);
    }
  };

  const handleVerify2FA = async (e) => {
    e.preventDefault();
    setError('');

    if (!twoFACode || twoFACode.length !== 6) {
      setError('Please enter a valid 6-digit code');
      return;
    }

    setVerifying(true);

    try {
      const response = await axios.post(`${API}/auth/verify-2fa`, {
        email: '', // Not needed when using session_token
        code: twoFACode,
        session_token: sessionToken
      }, {
        withCredentials: true
      });

      setUser(response.data.user);
      toast.success('2FA setup successful!');
      navigate('/dashboard');
    } catch (err) {
      setError(err.response?.data?.detail || '2FA verification failed');
      toast.error(err.response?.data?.detail || 'Invalid 2FA code');
    } finally {
      setVerifying(false);
    }
  };

  const copySecret = () => {
    navigator.clipboard.writeText(secret);
    setCopied(true);
    toast.success('Secret copied to clipboard');
    setTimeout(() => setCopied(false), 2000);
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-teal-600" />
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-teal-50 via-white to-slate-50 p-4">
      <Card className="w-full max-w-2xl">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Shield className="h-6 w-6 text-teal-600" />
            Setup Two-Factor Authentication
          </CardTitle>
          <CardDescription>
            Secure your account with 2FA. This is required for first-time login.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {error && (
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <div className="flex gap-3">
              <Smartphone className="h-5 w-5 text-blue-600 mt-0.5" />
              <div>
                <h3 className="font-semibold text-blue-900">Step 1: Install Authenticator App</h3>
                <p className="text-sm text-blue-700 mt-1">
                  Download Google Authenticator, Authy, or any TOTP-compatible app on your phone.
                </p>
              </div>
            </div>
          </div>

          <div className="space-y-4">
            <h3 className="font-semibold">Step 2: Scan QR Code</h3>
            <p className="text-sm text-slate-600">
              Open your authenticator app and scan this QR code:
            </p>
            {qrCode && (
              <div className="flex justify-center bg-white p-6 rounded-lg border">
                <img src={qrCode} alt="2FA QR Code" className="w-64 h-64" />
              </div>
            )}
          </div>

          <div className="space-y-2">
            <h3 className="font-semibold">Or enter this code manually:</h3>
            <div className="flex gap-2">
              <code className="flex-1 bg-slate-100 px-4 py-3 rounded-lg font-mono text-sm break-all">
                {secret}
              </code>
              <Button
                type="button"
                variant="outline"
                size="icon"
                onClick={copySecret}
              >
                {copied ? (
                  <Check className="h-4 w-4 text-green-600" />
                ) : (
                  <Copy className="h-4 w-4" />
                )}
              </Button>
            </div>
          </div>

          <form onSubmit={handleVerify2FA} className="space-y-4 pt-4 border-t">
            <div>
              <h3 className="font-semibold mb-3">Step 3: Verify Setup</h3>
              <Label htmlFor="twoFACode">Enter the 6-digit code from your app</Label>
              <Input
                id="twoFACode"
                type="text"
                placeholder="000000"
                value={twoFACode}
                onChange={(e) => {
                  setTwoFACode(e.target.value.replace(/\D/g, '').slice(0, 6));
                  setError('');
                }}
                maxLength={6}
                className="text-center text-2xl tracking-widest mt-2"
                autoFocus
              />
            </div>

            <Button type="submit" className="w-full" size="lg" disabled={verifying}>
              {verifying ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Verifying...
                </>
              ) : (
                'Complete Setup & Login'
              )}
            </Button>
          </form>

          <div className="text-center text-sm text-slate-500">
            <p>⚠️ Save your secret key in a safe place. You'll need it if you lose access to your phone.</p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
