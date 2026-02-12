import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Alert, AlertDescription } from '../components/ui/alert';
import { toast } from 'sonner';
import axios from 'axios';
import { Loader2, User, Lock } from 'lucide-react';

const API_BASE = process.env.REACT_APP_BACKEND_URL || 'http://localhost:3000';
const API = `${API_BASE}/api`;

export default function LoginPage() {
  const navigate = useNavigate();
  const { setUser } = useAuth();
  const [formData, setFormData] = useState({
    username: '',
    password: ''
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value
    });
    setError('');
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');

    if (!formData.username || !formData.password) {
      setError('All fields are required');
      return;
    }

    setLoading(true);

    try {
      console.log('Attempting login...', formData.username);
      const response = await axios.post(`${API}/auth/login`, formData);
      // Removed withCredentials: true to avoid CORS issues

      console.log('Login response:', response.data);

      // Check if response has user data
      if (response.data && response.data.user) {
        // Store session token in localStorage
        if (response.data.session_token) {
          localStorage.setItem('session_token', response.data.session_token);
        }
        
        // Direct login after password verification
        setUser(response.data.user);
        toast.success('Login successful!');
        navigate('/dashboard');
      } else {
        console.error('No user data in response:', response.data);
        setError('Login failed. Invalid response from server.');
        toast.error('Login failed. Invalid response from server.');
      }
    } catch (err) {
      console.error('Login error:', err);
      console.error('Error response:', err.response?.data);
      
      // Handle error detail properly (object or string)
      let errorMsg = 'Login failed. Please try again.';
      
      if (err.response?.data?.detail) {
        const detail = err.response.data.detail;
        if (typeof detail === 'string') {
          errorMsg = detail;
        } else if (typeof detail === 'object') {
          // Handle object detail
          errorMsg = detail.message || detail[0]?.msg || 'Login failed. Please try again.';
        } else if (Array.isArray(detail)) {
          errorMsg = detail[0]?.msg || 'Login failed. Please try again.';
        }
      }
      
      // If email not verified error, show manual verification option
      if (errorMsg.includes('Email not verified')) {
        setError(
          <div>
            <p>{errorMsg}</p>
            <button
              onClick={async () => {
                try {
                  await axios.post(`${API}/auth/manual-verify`, { username: formData.username });
                  toast.success('Email verified! Please try logging in again.');
                  setError('');
                } catch (e) {
                  toast.error('Manual verification failed');
                }
              }}
              className="mt-2 text-sm text-teal-600 hover:text-teal-700 underline"
            >
              Click here to verify manually (for testing)
            </button>
          </div>
        );
      } else {
        setError(errorMsg);
      }
      toast.error(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-teal-50 via-white to-slate-50 p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>Welcome Back</CardTitle>
          <CardDescription>
            Login to your Bizupy account
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleLogin} className="space-y-4">
            {error && (
              <Alert variant="destructive">
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            )}

            <div>
              <Label htmlFor="username">Username</Label>
              <div className="relative">
                <User className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
                <Input
                  id="username"
                  name="username"
                  type="text"
                  placeholder="johndoe"
                  value={formData.username}
                  onChange={handleChange}
                  className="pl-10"
                  required
                />
              </div>
            </div>

            <div>
              <Label htmlFor="password">Password</Label>
              <div className="relative">
                <Lock className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
                <Input
                  id="password"
                  name="password"
                  type="password"
                  placeholder="••••••••"
                  value={formData.password}
                  onChange={handleChange}
                  className="pl-10"
                  required
                />
              </div>
            </div>

            <div className="text-right">
              <button
                type="button"
                onClick={() => navigate('/forgot-password')}
                className="text-sm text-teal-600 hover:text-teal-700"
              >
                Forgot password?
              </button>
            </div>

            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Logging in...
                </>
              ) : (
                'Login'
              )}
            </Button>

            <div className="text-center text-sm">
              Don't have an account?{' '}
              <button
                type="button"
                onClick={() => navigate('/signup')}
                className="text-teal-600 hover:text-teal-700 font-medium"
              >
                Sign up
              </button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
