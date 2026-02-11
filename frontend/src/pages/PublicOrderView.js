import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { Package, CheckCircle, Truck, CreditCard, FileText } from 'lucide-react';
import axios from 'axios';

const API_BASE = process.env.REACT_APP_BACKEND_URL || 'http://localhost:3000';
const API = `${API_BASE}/api`;

const PublicOrderView = () => {
  const { orderId } = useParams();
  const [order, setOrder] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchOrder();
  }, [orderId]);

  const fetchOrder = async () => {
    try {
      const response = await axios.get(`${API}/api/omc/public/${orderId}`);
      setOrder(response.data);
    } catch (err) {
      setError('Order not found');
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status) => {
    const colors = {
      'PO_CAPTURED': 'bg-blue-100 text-blue-700',
      'READY': 'bg-purple-100 text-purple-700',
      'INVOICED': 'bg-yellow-100 text-yellow-700',
      'DISPATCHED': 'bg-orange-100 text-orange-700',
      'LR_UPLOADED': 'bg-cyan-100 text-cyan-700',
      'GOODS_RECEIVED': 'bg-indigo-100 text-indigo-700',
      'GRN_COMPLETED': 'bg-pink-100 text-pink-700',
      'PARTIALLY_PAID': 'bg-teal-100 text-teal-700',
      'PAID': 'bg-green-100 text-green-700'
    };
    return colors[status] || 'bg-gray-100 text-gray-700';
  };

  const getStatusLabel = (status) => {
    const labels = {
      'PO_CAPTURED': 'PO Received',
      'READY': 'Ready to Ship',
      'INVOICED': 'Invoiced',
      'DISPATCHED': 'Dispatched',
      'LR_UPLOADED': 'In Transit',
      'GOODS_RECEIVED': 'Delivered',
      'GRN_COMPLETED': 'GRN Done',
      'PARTIALLY_PAID': 'Part Paid',
      'PAID': 'Paid'
    };
    return labels[status] || status;
  };

  const getProgress = (status) => {
    const steps = ['PO_CAPTURED', 'READY', 'INVOICED', 'DISPATCHED', 'LR_UPLOADED', 'GOODS_RECEIVED', 'GRN_COMPLETED', 'PAID'];
    const current = steps.indexOf(status.replace('PARTIALLY_PAID', 'GRN_COMPLETED'));
    return ((current + 1) / steps.length) * 100;
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-slate-50">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
      </div>
    );
  }

  if (error || !order) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-slate-50">
        <div className="text-center">
          <Package className="h-16 w-16 text-slate-300 mx-auto mb-4" />
          <p className="text-slate-600">{error || 'Order not found'}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 py-8 px-4">
      <div className="max-w-2xl mx-auto">
        {/* Header */}
        <div className="bg-white rounded-lg border border-slate-200 p-6 mb-4">
          <div className="text-center mb-4">
            <h1 className="text-2xl font-bold font-manrope text-slate-900">Bizupy</h1>
            <p className="text-sm text-slate-600 mt-1">Order Tracking</p>
          </div>
          
          <div className="border-t border-slate-200 pt-4">
            <div className="flex items-center justify-between mb-4">
              <div>
                <p className="text-sm text-slate-600">PO Number</p>
                <p className="text-lg font-semibold font-manrope text-slate-900">{order.po_number}</p>
              </div>
              <span className={`px-4 py-2 rounded-full text-sm font-semibold ${getStatusColor(order.status)}`}>
                {getStatusLabel(order.status)}
              </span>
            </div>

            <div className="mb-4">
              <p className="text-sm text-slate-600">Invoice Value</p>
              <p className="text-2xl font-bold font-manrope text-primary">Rs.{order.invoice_value?.toLocaleString('en-IN')}</p>
            </div>

            {order.outstanding_amount > 0 && (
              <div className="bg-yellow-50 border border-yellow-200 rounded-md p-3">
                <p className="text-sm text-yellow-800">
                  <span className="font-semibold">Rs.{order.paid_amount?.toLocaleString('en-IN')}</span> received, 
                  <span className="font-semibold ml-1">Rs.{order.outstanding_amount?.toLocaleString('en-IN')}</span> outstanding
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Progress Timeline */}
        <div className="bg-white rounded-lg border border-slate-200 p-6">
          <h3 className="font-semibold text-slate-900 mb-4">Order Progress</h3>
          
          <div className="mb-6">
            <div className="h-3 bg-slate-100 rounded-full overflow-hidden">
              <div
                className="h-full bg-primary transition-all duration-500"
                style={{ width: `${getProgress(order.status)}%` }}
              />
            </div>
          </div>

          {/* Timeline Steps */}
          <div className="space-y-4">
            {order.status_timeline?.map((entry, idx) => (
              <div key={idx} className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center flex-shrink-0">
                  <CheckCircle className="h-4 w-4 text-white" />
                </div>
                <div className="flex-1">
                  <p className="font-medium text-slate-900">{getStatusLabel(entry.status)}</p>
                  <p className="text-sm text-slate-600">{new Date(entry.timestamp).toLocaleString('en-IN')}</p>
                  {entry.notes && <p className="text-sm text-slate-500 mt-1">{entry.notes}</p>}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Footer */}
        <div className="mt-6 text-center">
          <p className="text-sm text-slate-500">
            Powered by <span className="font-semibold text-primary">Bizupy</span>
          </p>
          <p className="text-xs text-slate-400 mt-1">
            For support, contact your seller
          </p>
        </div>
      </div>
    </div>
  );
};

export default PublicOrderView;
