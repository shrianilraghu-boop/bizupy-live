import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Calendar, FileText, Download, Loader2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { api } from '../contexts/AuthContext';
import { toast } from 'sonner';

const CustomerLedger = () => {
  const { customerId } = useParams();
  const navigate = useNavigate();
  
  const [customer, setCustomer] = useState(null);
  const [summary, setSummary] = useState({
    total_business: 0,
    total_received: 0,
    total_outstanding: 0
  });
  const [invoiceInfo, setInvoiceInfo] = useState([]);
  const [ledgerData, setLedgerData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  
  // Date range state
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [showDateDialog, setShowDateDialog] = useState(false);

  useEffect(() => {
    loadCustomerData();
  }, [customerId]);

  const loadCustomerData = async () => {
    try {
      setLoading(true);
      // Load initial data without date filter to show summary
      const response = await api.get(`/customers/${customerId}/ledger`);
      setCustomer(response.data.customer);
      setSummary(response.data.summary);
      setInvoiceInfo(response.data.invoice_info || []);
      setLedgerData(response.data.ledger);
    } catch (error) {
      console.error('Error loading customer ledger:', error);
      toast.error('Failed to load customer ledger');
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateLedger = async () => {
    if (!startDate || !endDate) {
      toast.error('Please select both start and end dates');
      return;
    }

    try {
      setGenerating(true);
      const params = {
        start_date: startDate,
        end_date: endDate
      };
      
      const response = await api.get(`/customers/${customerId}/ledger`, { params });
      setLedgerData(response.data.ledger);
      setSummary(response.data.summary);
      setInvoiceInfo(response.data.invoice_info || []);
      setShowDateDialog(false);
      toast.success('Ledger generated successfully');
    } catch (error) {
      console.error('Error generating ledger:', error);
      toast.error('Failed to generate ledger');
    } finally {
      setGenerating(false);
    }
  };

  const handleResetDates = async () => {
    setStartDate('');
    setEndDate('');
    setShowDateDialog(false);
    loadCustomerData();
  };

  const handleExportPDF = async () => {
    try {
      const params = new URLSearchParams();
      if (startDate) params.append('start_date', startDate);
      if (endDate) params.append('end_date', endDate);
      
      const response = await api.get(`/customers/${customerId}/ledger/export?${params.toString()}`, {
        responseType: 'blob'
      });
      
      // Create download link
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `customer_ledger_${customer?.name?.replace(/\s+/g, '_')}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      
      toast.success('PDF downloaded successfully');
    } catch (error) {
      console.error('Error exporting PDF:', error);
      toast.error('Failed to export PDF');
    }
  };

  const formatCurrency = (amount) => {
    return `₹${amount.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return '-';
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
      </div>
    );
  }

  if (!customer) {
    return (
      <div className="text-center py-12">
        <p className="text-slate-600">Customer not found</p>
        <Button onClick={() => navigate('/customers')} className="mt-4">
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to Customers
        </Button>
      </div>
    );
  }

  return (
    <div data-testid="customer-ledger-page" className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button
            data-testid="back-button"
            onClick={() => navigate('/customers')}
            variant="outline"
            size="sm"
          >
            <ArrowLeft className="h-4 w-4 mr-2" />
            Back
          </Button>
          <div>
            <h1 className="text-3xl font-bold font-manrope text-slate-900">{customer.name}</h1>
            <p className="text-slate-600 mt-1">Customer Ledger</p>
          </div>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white rounded-lg border border-slate-200 p-6">
          <p className="text-sm text-slate-600 mb-2">Total Business Done</p>
          <p className="text-2xl font-bold font-manrope text-slate-900 tabular-nums">
            {formatCurrency(summary.total_business)}
          </p>
        </div>
        <div className="bg-white rounded-lg border border-slate-200 p-6">
          <p className="text-sm text-slate-600 mb-2">Total Received</p>
          <p className="text-2xl font-bold font-manrope text-green-600 tabular-nums">
            {formatCurrency(summary.total_received)}
          </p>
        </div>
        <div className="bg-white rounded-lg border border-slate-200 p-6">
          <p className="text-sm text-slate-600 mb-2">Total Outstanding</p>
          <p className="text-2xl font-bold font-manrope text-orange-600 tabular-nums">
            {formatCurrency(summary.total_outstanding)}
          </p>
        </div>
      </div>

      {/* Invoice Information */}
      {invoiceInfo && invoiceInfo.length > 0 && (
        <div className="bg-white rounded-lg border border-slate-200 p-6">
          <h3 className="text-lg font-semibold text-slate-900 mb-4">Invoice Details</h3>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-200">
                  <th className="px-4 py-2 text-left text-sm font-semibold text-slate-700">Invoice Number</th>
                  <th className="px-4 py-2 text-left text-sm font-semibold text-slate-700">Invoice Date</th>
                  <th className="px-4 py-2 text-left text-sm font-semibold text-slate-700">PO Number</th>
                </tr>
              </thead>
              <tbody>
                {invoiceInfo.map((inv, idx) => (
                  <tr key={idx} className="border-b border-slate-100">
                    <td className="px-4 py-2 text-sm text-slate-900 font-medium">{inv.invoice_number}</td>
                    <td className="px-4 py-2 text-sm text-slate-600">{formatDate(inv.invoice_date)}</td>
                    <td className="px-4 py-2 text-sm text-slate-600">{inv.po_number}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Date Range Filter */}
      <div className="bg-white rounded-lg border border-slate-200 p-6">
        <div className="flex flex-col sm:flex-row sm:items-end gap-4">
          <div className="flex-1">
            <Label htmlFor="start-date">From Date</Label>
            <Input
              id="start-date"
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="mt-1"
            />
          </div>
          <div className="flex-1">
            <Label htmlFor="end-date">To Date</Label>
            <Input
              id="end-date"
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="mt-1"
            />
          </div>
          <div className="flex gap-2">
            <Button
              data-testid="generate-ledger-btn"
              onClick={handleGenerateLedger}
              disabled={generating || !startDate || !endDate}
              className="bg-primary hover:bg-primary/90"
            >
              {generating ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Generating...
                </>
              ) : (
                <>
                  <FileText className="h-4 w-4 mr-2" />
                  Generate Ledger
                </>
              )}
            </Button>
            <Button
              data-testid="export-pdf-btn"
              onClick={handleExportPDF}
              variant="outline"
              disabled={ledgerData.length === 0}
            >
              <Download className="h-4 w-4 mr-2" />
              Export PDF
            </Button>
            {(startDate || endDate) && (
              <Button
                onClick={handleResetDates}
                variant="outline"
              >
                Show All
              </Button>
            )}
          </div>
        </div>
      </div>

      {/* Ledger Table */}
      {ledgerData.length > 0 ? (
        <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200">
                  <th className="px-4 py-3 text-left text-xs font-semibold text-slate-700 uppercase tracking-wider">Payment Type</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-slate-700 uppercase tracking-wider">Products</th>
                  <th className="px-4 py-3 text-right text-xs font-semibold text-slate-700 uppercase tracking-wider">Qty</th>
                  <th className="px-4 py-3 text-right text-xs font-semibold text-slate-700 uppercase tracking-wider">Invoice Amount</th>
                  <th className="px-4 py-3 text-right text-xs font-semibold text-slate-700 uppercase tracking-wider">Payment Received</th>
                  <th className="px-4 py-3 text-right text-xs font-semibold text-slate-700 uppercase tracking-wider">Payment Date</th>
                  <th className="px-4 py-3 text-right text-xs font-semibold text-slate-700 uppercase tracking-wider">Running Balance</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {ledgerData.map((entry, index) => (
                  <tr 
                    key={index}
                    data-testid={`ledger-entry-${index}`}
                    className={`hover:bg-slate-50 ${entry.type === 'payment' ? 'bg-green-50/30' : ''}`}
                  >
                    <td className="px-4 py-3 text-sm text-slate-900 whitespace-nowrap">
                      {entry.payment_method || '-'}
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-600 max-w-xs truncate">{entry.products || '-'}</td>
                    <td className="px-4 py-3 text-sm text-slate-900 text-right tabular-nums">
                      {entry.quantity > 0 ? entry.quantity : '-'}
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-900 text-right font-medium tabular-nums">
                      {entry.invoice_amount > 0 ? formatCurrency(entry.invoice_amount) : '-'}
                    </td>
                    <td className="px-4 py-3 text-sm text-green-600 text-right font-medium tabular-nums">
                      {entry.payment_received > 0 ? formatCurrency(entry.payment_received) : '-'}
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-600 text-right whitespace-nowrap">
                      {entry.payment_date ? formatDate(entry.payment_date) : '-'}
                    </td>
                    <td className={`px-4 py-3 text-sm text-right font-bold tabular-nums ${
                      entry.running_balance > 0 ? 'text-orange-600' : 
                      entry.running_balance < 0 ? 'text-red-600' : 'text-green-600'
                    }`}>
                      {formatCurrency(entry.running_balance)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="bg-white rounded-lg border border-slate-200 p-12 text-center">
          <FileText className="h-12 w-12 text-slate-300 mx-auto mb-4" />
          <p className="text-slate-600 text-lg">No transactions found for selected period</p>
          <p className="text-slate-500 text-sm mt-2">
            {startDate && endDate 
              ? 'Try selecting a different date range' 
              : 'Select a date range and click "Generate Ledger" to view transactions'}
          </p>
        </div>
      )}
    </div>
  );
};

export default CustomerLedger;
