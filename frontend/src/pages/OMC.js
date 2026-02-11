import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Package, Upload, FileText, Truck, CreditCard, CheckCircle, Clock, AlertCircle, Plus, ChevronRight, Calendar, User, MapPin, IndianRupee, Send, Box, ClipboardCheck, Search, Download, Filter, MessageSquare, Share2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { api } from '../contexts/AuthContext';
import { toast } from 'sonner';
import UpgradeModal from '../components/UpgradeModal';

const OMC = () => {
  const navigate = useNavigate();
  const [omcs, setOmcs] = useState([]);
  const [allOmcs, setAllOmcs] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedStatus, setSelectedStatus] = useState('all');
  const [showPOUpload, setShowPOUpload] = useState(false);
  const [showManualPO, setShowManualPO] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [showDateFilter, setShowDateFilter] = useState(false);
  const [dateRange, setDateRange] = useState({ from: '', to: '' });
  const [showUpgradeModal, setShowUpgradeModal] = useState(false);
  const [upgradeFeature, setUpgradeFeature] = useState('po_upload');
  
  // New state for GRN and IVR features
  const [showGRNDialog, setShowGRNDialog] = useState(false);
  const [selectedOmcForGRN, setSelectedOmcForGRN] = useState(null);
  const [showReminderDialog, setShowReminderDialog] = useState(false);
  const [selectedOmcForReminder, setSelectedOmcForReminder] = useState(null);

  useEffect(() => {
    fetchOMCs();
    fetchStats();
  }, [selectedStatus]);

  const fetchOMCs = async () => {
    try {
      const url = selectedStatus === 'all' ? '/omc/records' : `/omc/records?tab=${selectedStatus}`;
      const response = await api.get(url);
      setAllOmcs(response.data);
      setOmcs(response.data);
    } catch (error) {
      toast.error('Failed to load orders');
    } finally {
      setLoading(false);
    }
  };

  const fetchStats = async () => {
    try {
      const response = await api.get('/omc/stats');
      setStats(response.data);
    } catch (error) {
      console.error('Failed to load stats');
    }
  };

  const handleSearch = async () => {
    if (!searchQuery.trim()) {
      setOmcs(allOmcs);
      return;
    }

    try {
      const response = await api.get(`/omc/search?query=${searchQuery}`);
      if (response.data.found) {
        setOmcs([response.data.omc]);
        toast.success('PO found!');
      } else {
        setOmcs([]);
        toast.error('No matching PO found');
      }
    } catch (error) {
      toast.error('Search failed');
    }
  };

  const handleDateFilter = () => {
    if (!dateRange.from || !dateRange.to) {
      setOmcs(allOmcs);
      return;
    }

    const filtered = allOmcs.filter(omc => {
      const created = omc.created_at.split('T')[0];
      return created >= dateRange.from && created <= dateRange.to;
    });

    setOmcs(filtered);
    toast.success(`${filtered.length} orders found in date range`);
  };

  const clearFilters = () => {
    setSearchQuery('');
    setDateRange({ from: '', to: '' });
    setOmcs(allOmcs);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
      </div>
    );
  }

  const statusTabs = [
    { key: 'all', label: 'All' },
    { key: 'PO_RECEIVED', label: 'PO Received' },
    { key: 'READY', label: 'Ready' },
    { key: 'INVOICED', label: 'Invoiced' },
    { key: 'DISPATCHED', label: 'Dispatched' },
    { key: 'LR', label: 'LR' },
    { key: 'RECEIVED', label: 'Received' },
    { key: 'GRN', label: 'GRN' },
    { key: 'PART_PAID', label: 'Part Paid' },
    { key: 'PAID', label: 'Paid' }
  ];

  return (
    <div data-testid="omc-page" className="space-y-4 md:space-y-6 animate-fade-in">
      {/* Upgrade Modal */}
      <UpgradeModal
        isOpen={showUpgradeModal}
        onClose={() => setShowUpgradeModal(false)}
        feature={upgradeFeature}
        currentPlan={0}
      />

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold font-manrope text-slate-900">Order Management</h1>
          <p className="mt-1 md:mt-2 text-sm md:text-base text-slate-600">Track orders from PO to payment</p>
        </div>
        <div className="flex flex-col sm:flex-row gap-2 md:gap-3">
          <Button
            data-testid="upload-po-btn"
            onClick={() => setShowPOUpload(true)}
            className="bg-primary hover:bg-primary/90 text-sm md:text-base"
          >
            <Upload className="h-4 w-4 mr-2" />
            Upload PO
          </Button>
          <Button
            data-testid="manual-po-btn"
            onClick={() => setShowManualPO(true)}
            variant="outline"
            className="text-sm md:text-base"
          >
            <Plus className="h-4 w-4 mr-2" />
            Manual PO
          </Button>
        </div>
      </div>

      {/* Stats Overview */}
      {stats && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 md:gap-4">
          <div className="bg-white rounded-lg border border-slate-200 p-3 md:p-4">
            <p className="text-xs md:text-sm text-slate-600">Total Orders</p>
            <p className="text-xl md:text-2xl font-bold font-manrope text-slate-900 mt-1">{stats.total_omcs}</p>
          </div>
          <div className="bg-white rounded-lg border border-slate-200 p-3 md:p-4">
            <p className="text-xs md:text-sm text-slate-600">Pending</p>
            <p className="text-xl md:text-2xl font-bold font-manrope text-orange-600 mt-1">
              {(stats.status_counts?.PO_CAPTURED || 0) + (stats.status_counts?.READY || 0)}
            </p>
          </div>
          <div className="bg-white rounded-lg border border-slate-200 p-3 md:p-4">
            <p className="text-xs md:text-sm text-slate-600">Completed</p>
            <p className="text-xl md:text-2xl font-bold font-manrope text-green-600 mt-1">
              {stats.completed_orders || 0}
            </p>
          </div>
          <div className="bg-white rounded-lg border border-slate-200 p-3 md:p-4">
            <p className="text-xs md:text-sm text-slate-600">Overdue POs</p>
            <p className="text-xl md:text-2xl font-bold font-manrope text-red-600 mt-1">{stats.overdue_pos || 0}</p>
          </div>
        </div>
      )}

      {/* Search and Date Filter */}
      <div className="bg-white rounded-lg border border-slate-200 p-3 md:p-4 space-y-2 md:space-y-3">
        <div className="flex flex-col sm:flex-row gap-2 md:gap-3">
          <div className="flex-1 flex gap-2">
            <input
              type="text"
              placeholder="Search by PO number..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
              className="flex-1 px-3 md:px-4 py-2 text-sm md:text-base border border-slate-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary"
            />
            <Button onClick={handleSearch} size="sm" className="flex-shrink-0">
              <Search className="h-4 w-4 mr-0 sm:mr-2" />
              <span className="hidden sm:inline">Search</span>
            </Button>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={() => setShowDateFilter(!showDateFilter)}
            className="flex-shrink-0"
          >
            <Filter className="h-4 w-4 mr-0 sm:mr-2" />
            <span className="hidden sm:inline">Date Filter</span>
            <span className="sm:hidden">Filter</span>
          </Button>
        </div>

        {showDateFilter && (
          <div className="flex flex-col sm:flex-row gap-2 md:gap-3 pt-2 md:pt-3 border-t border-slate-200">
            <div className="flex-1">
              <label className="block text-xs md:text-sm font-medium text-slate-700 mb-1">From Date</label>
              <input
                type="date"
                value={dateRange.from}
                onChange={(e) => setDateRange({ ...dateRange, from: e.target.value })}
                className="w-full px-2 md:px-3 py-2 text-sm md:text-base border border-slate-300 rounded-md"
              />
            </div>
            <div className="flex-1">
              <label className="block text-xs md:text-sm font-medium text-slate-700 mb-1">To Date</label>
              <input
                type="date"
                value={dateRange.to}
                onChange={(e) => setDateRange({ ...dateRange, to: e.target.value })}
                className="w-full px-2 md:px-3 py-2 text-sm md:text-base border border-slate-300 rounded-md"
              />
            </div>
            <div className="flex items-end gap-2">
              <Button onClick={handleDateFilter} size="sm" className="flex-1 sm:flex-none">Apply</Button>
              <Button variant="outline" size="sm" onClick={clearFilters} className="flex-1 sm:flex-none">Clear</Button>
            </div>
          </div>
        )}
      </div>

      {/* Status Filter */}
      <div className="flex gap-2 overflow-x-auto pb-2 -mx-3 px-3 md:mx-0 md:px-0">
        {statusTabs.map(tab => (
          <button
            key={tab.key}
            onClick={() => setSelectedStatus(tab.key)}
            className={`px-3 md:px-4 py-1.5 md:py-2 rounded-md text-xs md:text-sm font-medium whitespace-nowrap transition-colors flex-shrink-0 ${
              selectedStatus === tab.key
                ? 'bg-primary text-white'
                : 'bg-white text-slate-700 border border-slate-200 hover:bg-slate-50'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* OMC List */}
      <div className="space-y-4">
        {omcs.length > 0 ? (
          omcs.map((omc) => (
            <OMCCard 
              key={omc.id} 
              omc={omc} 
              onRefresh={() => { fetchOMCs(); fetchStats(); }}
              setShowGRNDialog={setShowGRNDialog}
              setSelectedOmcForGRN={setSelectedOmcForGRN}
              setShowReminderDialog={setShowReminderDialog}
              setSelectedOmcForReminder={setSelectedOmcForReminder}
            />
          ))
        ) : (
          <div className="bg-white rounded-lg border border-slate-200 p-12 text-center">
            <Package className="h-12 w-12 text-slate-300 mx-auto mb-4" />
            <p className="text-slate-600">No orders found</p>
            <Button
              onClick={() => setShowPOUpload(true)}
              className="mt-4 bg-primary hover:bg-primary/90"
            >
              Upload First PO
            </Button>
          </div>
        )}
      </div>

      {/* Upload PO Modal */}
      {showPOUpload && (
        <POUploadModal 
          onClose={() => setShowPOUpload(false)} 
          onSuccess={() => { setShowPOUpload(false); fetchOMCs(); fetchStats(); }}
          setShowUpgradeModal={setShowUpgradeModal}
          setUpgradeFeature={setUpgradeFeature}
        />
      )}

      {/* Manual PO Modal */}
      {showManualPO && (
        <ManualPOModal onClose={() => setShowManualPO(false)} onSuccess={() => { setShowManualPO(false); fetchOMCs(); fetchStats(); }} />
      )}
      
      {/* GRN Dialog */}
      {showGRNDialog && selectedOmcForGRN && (
        <GRNDialog 
          omc={selectedOmcForGRN} 
          onClose={() => { setShowGRNDialog(false); setSelectedOmcForGRN(null); }} 
          onSuccess={() => { setShowGRNDialog(false); setSelectedOmcForGRN(null); fetchOMCs(); fetchStats(); }} 
        />
      )}
      
      {/* Payment Reminder Dialog */}
      {showReminderDialog && selectedOmcForReminder && (
        <PaymentReminderDialog 
          omc={selectedOmcForReminder} 
          onClose={() => { setShowReminderDialog(false); setSelectedOmcForReminder(null); }} 
          onSuccess={() => { setShowReminderDialog(false); setSelectedOmcForReminder(null); }} 
        />
      )}
    </div>
  );
};

// OMC Card Component
const OMCCard = ({ omc, onRefresh, setShowGRNDialog, setSelectedOmcForGRN, setShowReminderDialog, setSelectedOmcForReminder }) => {
  const navigate = useNavigate();
  const [expanded, setExpanded] = useState(false);
  const [po, setPO] = useState(null);
  const [lr, setLR] = useState(null);
  const [showActions, setShowActions] = useState(false);

  // Fetch PO immediately on mount to show PO number
  useEffect(() => {
    fetchPO();
  }, [omc.po_id]);

  useEffect(() => {
    if (expanded && omc.lr_id && !lr) {
      fetchLR();
    }
  }, [expanded]);

  const fetchPO = async () => {
    try {
      const response = await api.get(`/omc/purchase-orders/${omc.po_id}`);
      setPO(response.data);
    } catch (error) {
      console.error('Failed to load PO details');
    }
  };

  const fetchLR = async () => {
    try {
      const response = await api.get(`/omc/lr/${omc.lr_id}`);
      setLR(response.data);
    } catch (error) {
      console.error('Failed to load LR details');
    }
  };

  const downloadPDF = async () => {
    try {
      const response = await api.get(`/omc/records/${omc.id}/export-pdf`, {
        responseType: 'blob' // Important: Tell axios to expect binary data
      });
      
      // Create a blob from the PDF data
      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `OMC_Report_${po?.po_number || omc.id}.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      toast.success('OMC report downloaded successfully');
    } catch (error) {
      console.error('PDF download error:', error);
      toast.error('Failed to download PDF');
    }
  };

  const getStatusBadge = (status) => {
    const statusConfig = {
      'PO_CAPTURED': { label: 'PO Received', color: 'bg-blue-100 text-blue-700' },
      'READY': { label: 'Ready to Ship', color: 'bg-purple-100 text-purple-700' },
      'INVOICED': { label: 'Invoiced', color: 'bg-yellow-100 text-yellow-700' },
      'DISPATCHED': { label: 'Dispatched', color: 'bg-orange-100 text-orange-700' },
      'LR_UPLOADED': { label: 'LR Uploaded', color: 'bg-cyan-100 text-cyan-700' },
      'GOODS_RECEIVED': { label: 'Goods Received', color: 'bg-indigo-100 text-indigo-700' },
      'GRN_COMPLETED': { label: 'GRN Done', color: 'bg-pink-100 text-pink-700' },
      'PARTIALLY_PAID': { label: 'Part Paid', color: 'bg-teal-100 text-teal-700' },
      'PAID': { label: 'Paid', color: 'bg-green-100 text-green-700' }
    };
    const config = statusConfig[status] || statusConfig['PO_CAPTURED'];
    return <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold ${config.color}`}>{config.label}</span>;
  };

  // Generate one-line status explanation
  const getOneLineStatus = () => {
    if (!omc || !po) return '';
    
    switch(omc.status) {
      case 'PO_CAPTURED':
        return 'Order received, pending ready confirmation';
      case 'READY':
        return 'Goods ready, invoice pending';
      case 'INVOICED':
        return 'Invoice generated, waiting for dispatch';
      case 'DISPATCHED':
        return 'Dispatched, LR pending';
      case 'LR_UPLOADED':
        return 'In transit, awaiting delivery confirmation';
      case 'GOODS_RECEIVED':
        return 'Goods received, GRN pending';
      case 'GRN_COMPLETED':
        return 'GRN completed, payment pending';
      case 'PARTIALLY_PAID':
        return `₹${omc.paid_amount?.toLocaleString('en-IN')} received, ₹${omc.outstanding_amount?.toLocaleString('en-IN')} outstanding`;
      case 'PAID':
        return 'Fully paid and closed';
      default:
        return 'Status unknown';
    }
  };

  const copyWhatsAppLink = () => {
    const link = `${window.location.origin}/order/${omc.id}`;
    navigator.clipboard.writeText(link);
    toast.success('WhatsApp link copied! Share with customer.');
  };

  const getProgress = () => {
    const steps = ['PO_CAPTURED', 'READY', 'INVOICED', 'DISPATCHED', 'LR_UPLOADED', 'GOODS_RECEIVED', 'GRN_COMPLETED', 'PAID'];
    const current = steps.indexOf(omc.status.replace('PARTIALLY_PAID', 'GRN_COMPLETED'));
    return ((current + 1) / steps.length) * 100;
  };

  const handleGenerateInvoice = () => {
    navigate('/invoices?createFromPO=' + omc.po_id + '&omcId=' + omc.id);
  };

  const handleMarkDispatched = async () => {
    try {
      await api.put(`/omc/records/${omc.id}/status`, {
        status: 'DISPATCHED',
        notes: 'Goods dispatched'
      });
      toast.success('Marked as dispatched');
      onRefresh();
    } catch (error) {
      toast.error('Failed to update status');
    }
  };

  const handleMarkGoodsReceived = async () => {
    try {
      await api.put(`/omc/records/${omc.id}/status`, {
        status: 'GOODS_RECEIVED',
        notes: 'Goods received by buyer'
      });
      toast.success('Marked as goods received');
      onRefresh();
    } catch (error) {
      toast.error('Failed to update status');
    }
  };

  const handleMarkGRNComplete = async () => {
    try {
      await api.put(`/omc/records/${omc.id}/status`, {
        status: 'GRN_COMPLETED',
        notes: 'GRN completed'
      });
      toast.success('GRN marked complete');
      onRefresh();
    } catch (error) {
      toast.error('Failed to update status');
    }
  };

  const handleDeletePO = async () => {
    if (!window.confirm(`Delete PO "${po?.po_number}"? This action cannot be undone.`)) {
      return;
    }
    
    try {
      await api.delete(`/omc/purchase-orders/${omc.po_id}`);
      toast.success('Purchase Order deleted successfully');
      onRefresh();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || 'Failed to delete PO';
      toast.error(errorMsg);
    }
  };

  return (
    <div className="bg-white rounded-lg border border-slate-200 overflow-hidden hover:shadow-md transition-all">
      {/* Card Header */}
      <div className="p-4 md:p-6">
        <div className="flex items-start justify-between gap-3">
          <div className="flex-1 min-w-0">
            <div className="flex flex-col sm:flex-row sm:items-center gap-2 mb-2">
              <h3 className="text-base md:text-lg font-semibold font-manrope text-slate-900 truncate">
                {po?.po_number || 'Loading...'}
              </h3>
              {getStatusBadge(omc.status)}
            </div>
            <div className="flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-4 text-xs md:text-sm text-slate-600">
              <span className="flex items-center gap-1">
                <User className="h-3 w-3 md:h-4 md:w-4 flex-shrink-0" />
                <span className="truncate">{po?.buyer_name || 'Loading...'}</span>
              </span>
              <span className="flex items-center gap-1">
                <IndianRupee className="h-3 w-3 md:h-4 md:w-4 flex-shrink-0" />
                ₹{omc.total_amount?.toLocaleString('en-IN')}
              </span>
            </div>
          </div>
          <div className="flex gap-1 md:gap-2 flex-shrink-0">
            {(omc.status === 'GRN_COMPLETED' || omc.status === 'PAID' || omc.status === 'PARTIALLY_PAID') && (
              <button
                onClick={downloadPDF}
                className="p-1.5 md:p-2 hover:bg-slate-100 rounded-md transition-colors"
                title="Download OMC Report"
              >
                <Download className="h-4 w-4 md:h-5 md:w-5 text-primary" />
              </button>
            )}
            <button
              onClick={() => setExpanded(!expanded)}
              className="p-1.5 md:p-2 hover:bg-slate-100 rounded-md transition-colors"
            >
              <ChevronRight className={`h-4 w-4 md:h-5 md:w-5 text-slate-600 transition-transform ${expanded ? 'rotate-90' : ''}`} />
            </button>
          </div>
        </div>

        {/* Progress Bar */}
        <div className="mt-3 md:mt-4">
          <div className="h-1.5 md:h-2 bg-slate-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-primary transition-all duration-500"
              style={{ width: `${getProgress()}%` }}
            />
          </div>
        </div>

        {/* Payment Status */}
        {omc.status !== 'PO_CAPTURED' && omc.status !== 'READY' && omc.outstanding_amount > 0 && (
          <div className="mt-3 md:mt-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1 sm:gap-2 text-xs md:text-sm">
            <span className="text-slate-600">Paid: ₹{omc.paid_amount?.toLocaleString('en-IN')}</span>
            <span className="font-semibold text-red-600">Outstanding: ₹{omc.outstanding_amount?.toLocaleString('en-IN')}</span>
          </div>
        )}
      </div>

      {/* Expanded Content */}
      {expanded && po && (
        <div className="border-t border-slate-200 bg-slate-50 p-4 md:p-6 space-y-3 md:space-y-4">
          {/* PO Details */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 md:gap-4">
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">Buyer Details</p>
              <p className="text-sm text-slate-900">{po.buyer_name}</p>
              {po.buyer_address && <p className="text-xs md:text-sm text-slate-600">{po.buyer_address}</p>}
              {po.buyer_contact && <p className="text-xs md:text-sm text-slate-600">{po.buyer_contact}</p>}
            </div>
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">Order Info</p>
              <p className="text-sm text-slate-900">Expected Dispatch: {new Date(po.expected_dispatch_date).toLocaleDateString('en-IN')}</p>
              {po.payment_terms && <p className="text-xs md:text-sm text-slate-600">Terms: {po.payment_terms}</p>}
            </div>
          </div>

          {/* Items */}
          <div>
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">Items</p>
            <div className="space-y-2">
              {po.items?.map((item, idx) => (
                <div key={idx} className="flex justify-between items-start text-xs md:text-sm bg-white p-2 md:p-3 rounded-md">
                  <span className="text-slate-900 flex-1">{item.item_name} ({item.quantity} {item.unit})</span>
                  <span className="font-semibold text-slate-900 ml-2">₹{item.amount?.toLocaleString('en-IN')}</span>
                </div>
              ))}
            </div>
          </div>

          {/* LR Details */}
          {lr && (
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">Lorry Receipt Details</p>
              <div className="bg-white p-3 md:p-4 rounded-md space-y-2 text-xs md:text-sm">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  <div><span className="font-medium">LR Number:</span> {lr.lr_number}</div>
                  <div><span className="font-medium">LR Date:</span> {lr.lr_date}</div>
                  <div><span className="font-medium">Vehicle:</span> {lr.vehicle_number}</div>
                  <div><span className="font-medium">Driver:</span> {lr.driver_name}</div>
                  <div><span className="font-medium">Driver Mobile:</span> {lr.driver_mobile}</div>
                  <div><span className="font-medium">Transport Mode:</span> {lr.transport_mode}</div>
                  <div><span className="font-medium">Transporter:</span> {lr.transporter_name}</div>
                  <div><span className="font-medium">Freight:</span> ₹{lr.freight_amount?.toLocaleString('en-IN') || 'N/A'}</div>
                  <div><span className="font-medium">Origin:</span> {lr.origin}</div>
                  <div><span className="font-medium">Destination:</span> {lr.destination}</div>
                </div>
              </div>
            </div>
          )}

          {/* Timeline */}
          <div>
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">Timeline</p>
            <div className="space-y-2">
              {omc.status_timeline?.map((entry, idx) => (
                <div key={idx} className="flex items-start gap-2 text-xs md:text-sm">
                  <div className="w-1.5 h-1.5 md:w-2 md:h-2 rounded-full bg-primary mt-1.5 flex-shrink-0" />
                  <div className="flex-1 min-w-0">
                    <p className="text-slate-900 font-medium">{entry.status.replace(/_/g, ' ')}</p>
                    <p className="text-slate-600 text-xs">{new Date(entry.timestamp).toLocaleString('en-IN')}</p>
                    {entry.notes && <p className="text-slate-600 text-xs">{entry.notes}</p>}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Actions */}
          <div className="flex flex-wrap gap-2 pt-3 md:pt-4 border-t border-slate-200">
            {omc.status === 'PO_CAPTURED' && (
              <>
                <Button size="sm" onClick={() => handleMarkReady(omc.id, onRefresh)} className="text-xs md:text-sm">
                  <CheckCircle className="h-3 w-3 md:h-4 md:w-4 mr-1" /> <span className="hidden sm:inline">Mark </span>Ready
                </Button>
                <Button size="sm" variant="destructive" onClick={handleDeletePO} className="text-xs md:text-sm">
                  <AlertCircle className="h-3 w-3 md:h-4 md:w-4 mr-1" /> Delete<span className="hidden sm:inline"> PO</span>
                </Button>
              </>
            )}
            {omc.status === 'READY' && (
              <>
                <Button size="sm" onClick={handleGenerateInvoice} className="text-xs md:text-sm">
                  <FileText className="h-3 w-3 md:h-4 md:w-4 mr-1" /> Generate Invoice
                </Button>
                <Button size="sm" variant="outline" onClick={() => handleRevertStage(omc.id, onRefresh)} className="text-xs md:text-sm">
                  <ChevronRight className="h-3 w-3 md:h-4 md:w-4 mr-1 rotate-180" /> Go Back
                </Button>
              </>
            )}
            {omc.status === 'INVOICED' && (
              <>
                <Button size="sm" onClick={handleMarkDispatched} className="text-xs md:text-sm">
                  <Send className="h-3 w-3 md:h-4 md:w-4 mr-1" /> <span className="hidden sm:inline">Mark </span>Dispatched
                </Button>
                <Button size="sm" variant="outline" onClick={() => handleRevertStage(omc.id, onRefresh)} className="text-xs md:text-sm">
                  <ChevronRight className="h-3 w-3 md:h-4 md:w-4 mr-1 rotate-180" /> Go Back
                </Button>
              </>
            )}
            {omc.status === 'DISPATCHED' && (
              <>
                <Button size="sm" variant="outline" onClick={() => setShowActions('lr')} className="text-xs md:text-sm">
                  <Truck className="h-3 w-3 md:h-4 md:w-4 mr-1" /> Upload LR
                </Button>
                <Button size="sm" variant="outline" onClick={() => handleRevertStage(omc.id, onRefresh)} className="text-xs md:text-sm">
                  <ChevronRight className="h-3 w-3 md:h-4 md:w-4 mr-1 rotate-180" /> Go Back
                </Button>
              </>
            )}
            {omc.status === 'LR_UPLOADED' && (
              <>
                <Button size="sm" onClick={handleMarkGoodsReceived} className="text-xs md:text-sm">
                  <Box className="h-3 w-3 md:h-4 md:w-4 mr-1" /> <span className="hidden sm:inline">Mark </span>Received
                </Button>
                <Button size="sm" variant="outline" onClick={async () => {
                  if (window.confirm('Skip GRN and move directly to payment stage?')) {
                    try {
                      await api.post(`/omc/${omc.id}/skip-grn`);
                      toast.success('GRN skipped successfully');
                      onRefresh();
                    } catch (error) {
                      toast.error('Failed to skip GRN');
                    }
                  }
                }} className="text-xs md:text-sm">
                  Skip GRN
                </Button>
                <Button size="sm" variant="outline" onClick={() => handleRevertStage(omc.id, onRefresh)} className="text-xs md:text-sm">
                  <ChevronRight className="h-3 w-3 md:h-4 md:w-4 mr-1 rotate-180" /> Go Back
                </Button>
              </>
            )}
            {omc.status === 'GOODS_RECEIVED' && (
              <>
                <Button size="sm" onClick={() => { setSelectedOmcForGRN(omc); setShowGRNDialog(true); }} className="text-xs md:text-sm">
                  <ClipboardCheck className="h-3 w-3 md:h-4 md:w-4 mr-1" /> Upload GRN
                </Button>
                <Button size="sm" variant="outline" onClick={async () => {
                  if (window.confirm('Skip GRN and move directly to payment stage?')) {
                    try {
                      await api.post(`/omc/${omc.id}/skip-grn`);
                      toast.success('GRN skipped successfully');
                      onRefresh();
                    } catch (error) {
                      toast.error('Failed to skip GRN');
                    }
                  }
                }} className="text-xs md:text-sm">
                  Skip GRN
                </Button>
                <Button size="sm" variant="outline" onClick={() => handleRevertStage(omc.id, onRefresh)} className="text-xs md:text-sm">
                  <ChevronRight className="h-3 w-3 md:h-4 md:w-4 mr-1 rotate-180" /> Go Back
                </Button>
              </>
            )}
            {(omc.status === 'GRN_COMPLETED' || omc.status === 'PARTIALLY_PAID') && omc.outstanding_amount > 0 && (
              <>
                <Button size="sm" onClick={() => setShowActions('payment')} className="text-xs md:text-sm">
                  <CreditCard className="h-3 w-3 md:h-4 md:w-4 mr-1" /> Record Payment
                </Button>
                {omc.status === 'PARTIALLY_PAID' && (
                  <Button size="sm" variant="outline" onClick={() => { setSelectedOmcForReminder(omc); setShowReminderDialog(true); }} className="text-xs md:text-sm">
                    <MessageSquare className="h-3 w-3 md:h-4 md:w-4 mr-1" /> <span className="hidden sm:inline">Set </span>Reminder
                  </Button>
                )}
                <Button size="sm" variant="outline" onClick={() => handleRevertStage(omc.id, onRefresh)} className="text-xs md:text-sm">
                  <ChevronRight className="h-3 w-3 md:h-4 md:w-4 mr-1 rotate-180" /> Go Back
                </Button>
              </>
            )}
            {omc.status === 'INVOICED' && (
              <Button size="sm" variant="outline" onClick={() => setShowActions('ewb')} className="text-xs md:text-sm">
                <FileText className="h-3 w-3 md:h-4 md:w-4 mr-1" /> E-Way Bill
              </Button>
            )}
          </div>

          {/* Action Modals */}
          {showActions === 'lr' && <LRUploadModal omcId={omc.id} onClose={() => setShowActions(false)} onSuccess={() => { setShowActions(false); onRefresh(); }} />}
          {showActions === 'ewb' && <EWBModal omcId={omc.id} invoiceId={omc.invoice_id} onClose={() => setShowActions(false)} onSuccess={() => { setShowActions(false); onRefresh(); }} />}
          {showActions === 'payment' && <PaymentModal omcId={omc.id} outstanding={omc.outstanding_amount} onClose={() => setShowActions(false)} onSuccess={() => { setShowActions(false); onRefresh(); }} />}
        </div>
      )}
    </div>
  );
};

// Helper function for Mark Ready
const handleMarkReady = async (omcId, onRefresh) => {
  try {
    await api.put(`/omc/records/${omcId}/status`, {
      status: 'READY',
      notes: 'Goods packed and ready for dispatch'
    });
    toast.success('Order marked as ready');
    onRefresh();
  } catch (error) {
    toast.error('Failed to update status');
  }
};

// Revert to previous stage for editing
const handleRevertStage = async (omcId, onRefresh) => {
  if (!window.confirm('Are you sure you want to go back to the previous stage? This will allow you to make changes.')) {
    return;
  }
  
  try {
    const response = await api.post(`/omc/${omcId}/revert-stage`);
    toast.success(response.data.message);
    onRefresh();
  } catch (error) {
    toast.error(error.response?.data?.detail || 'Failed to revert stage');
  }
};

// PO Upload Modal Component (unchanged)
const POUploadModal = ({ onClose, onSuccess, setShowUpgradeModal, setUpgradeFeature }) => {
  const [uploading, setUploading] = useState(false);
  const [file, setFile] = useState(null);
  const [extractedData, setExtractedData] = useState(null);
  const [poData, setPoData] = useState(null);
  const [editing, setEditing] = useState(false);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) return;

    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await api.post('/omc/purchase-orders/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      
      // Fetch the created PO to show extracted data
      const poResponse = await api.get(`/omc/purchase-orders/${response.data.po_id}`);
      setPoData(poResponse.data);
      setExtractedData(poResponse.data);
      
      const confidence = response.data.confidence || 0;
      const confidencePercent = (confidence * 100).toFixed(0);
      
      if (response.data.needs_review) {
        toast.success(`PO extracted with ${confidencePercent}% confidence. Please review the data below.`, { duration: 5000 });
        setEditing(true);
      } else {
        toast.success(`PO extracted successfully with ${confidencePercent}% confidence!`);
      }
    } catch (error) {
      // Handle upgrade required errors
      if (error.response?.status === 403 || error.response?.status === 429) {
        const errorDetail = error.response?.data?.detail;
        
        if (typeof errorDetail === 'object' && errorDetail !== null) {
          const message = errorDetail.message || 'Upgrade required';
          toast.error(message, { duration: 4000 });
          
          if (errorDetail.upgrade_required) {
            onClose(); // Close upload modal
            setUpgradeFeature('po_upload');
            setShowUpgradeModal(true); // Show upgrade modal
          }
        } else {
          toast.error(errorDetail || 'Upload limit reached');
        }
      } else {
        const errorMsg = error.response?.data?.detail || 'Failed to upload PO';
        toast.error(typeof errorMsg === 'string' ? errorMsg : 'Failed to upload PO');
      }
      setUploading(false);
    } finally {
      setUploading(false);
    }
  };

  const handleSaveEdits = async () => {
    try {
      await api.put(`/omc/purchase-orders/${poData.id}`, poData);
      toast.success('PO updated successfully!');
      onSuccess();
    } catch (error) {
      toast.error('Failed to update PO');
    }
  };

  const updatePoField = (field, value) => {
    setPoData({ ...poData, [field]: value });
  };

  const updateItem = (index, field, value) => {
    const items = [...poData.items];
    items[index][field] = value;
    if (field === 'quantity' || field === 'rate') {
      items[index].amount = (parseFloat(items[index].quantity) || 0) * (parseFloat(items[index].rate) || 0);
    }
    setPoData({ ...poData, items });
  };

  // Show extracted data for review
  if (extractedData && editing) {
    return (
      <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4 overflow-y-auto">
        <div className="bg-white rounded-lg max-w-4xl w-full p-6 my-8 max-h-[90vh] overflow-y-auto">
          <div className="flex justify-between items-center mb-4">
            <h3 className="text-xl font-bold font-manrope">Review Extracted PO Data</h3>
            <div className="text-sm text-slate-600">
              Confidence: {((extractedData.extraction_confidence || 0) * 100).toFixed(0)}%
            </div>
          </div>

          <div className="space-y-6">
            {/* Basic Info */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Buyer Name *</label>
                <input
                  type="text"
                  value={poData.buyer_name || ''}
                  onChange={(e) => updatePoField('buyer_name', e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-md"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">PO Number *</label>
                <input
                  type="text"
                  value={poData.po_number || ''}
                  onChange={(e) => updatePoField('po_number', e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-md"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Expected Dispatch Date</label>
                <input
                  type="date"
                  value={poData.expected_dispatch_date?.split('T')[0] || ''}
                  onChange={(e) => updatePoField('expected_dispatch_date', e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-md"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Payment Terms</label>
                <input
                  type="text"
                  value={poData.payment_terms || ''}
                  onChange={(e) => updatePoField('payment_terms', e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-md"
                  placeholder="e.g., Net 30, Advance"
                />
              </div>
            </div>

            {/* Items */}
            <div>
              <h4 className="font-medium mb-3">Items</h4>
              <div className="space-y-3">
                {poData.items?.map((item, index) => (
                  <div key={index} className="grid grid-cols-5 gap-2 p-3 bg-slate-50 rounded border border-slate-200">
                    <div className="col-span-2">
                      <label className="block text-xs text-slate-600 mb-1">Item Name</label>
                      <input
                        type="text"
                        value={item.item_name || ''}
                        onChange={(e) => updateItem(index, 'item_name', e.target.value)}
                        className="w-full px-2 py-1 text-sm border border-slate-300 rounded"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-slate-600 mb-1">Quantity</label>
                      <input
                        type="number"
                        value={item.quantity || ''}
                        onChange={(e) => updateItem(index, 'quantity', e.target.value)}
                        className="w-full px-2 py-1 text-sm border border-slate-300 rounded"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-slate-600 mb-1">Rate</label>
                      <input
                        type="number"
                        value={item.rate || ''}
                        onChange={(e) => updateItem(index, 'rate', e.target.value)}
                        className="w-full px-2 py-1 text-sm border border-slate-300 rounded"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-slate-600 mb-1">Amount</label>
                      <input
                        type="number"
                        value={item.amount || ''}
                        readOnly
                        className="w-full px-2 py-1 text-sm border border-slate-300 rounded bg-slate-100"
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Total */}
            <div className="border-t pt-4">
              <div className="flex justify-between items-center text-lg font-semibold">
                <span>Total Amount:</span>
                <span>₹ {poData.total_amount?.toLocaleString('en-IN')}</span>
              </div>
            </div>

            {/* Actions */}
            <div className="flex gap-3 pt-4 border-t">
              <Button onClick={handleSaveEdits} className="flex-1">
                <CheckCircle className="w-4 h-4 mr-2" />
                Confirm & Save PO
              </Button>
              <Button variant="outline" onClick={onClose}>
                Cancel
              </Button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Show success summary after extraction (non-edit mode)
  if (extractedData && !editing) {
    return (
      <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
        <div className="bg-white rounded-lg max-w-2xl w-full p-6">
          <div className="text-center space-y-4">
            <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto">
              <CheckCircle className="w-10 h-10 text-green-600" />
            </div>
            <h3 className="text-2xl font-bold font-manrope">PO Extracted Successfully!</h3>
            <div className="bg-slate-50 rounded-lg p-4 space-y-2 text-left">
              <div className="flex justify-between">
                <span className="text-slate-600">Buyer:</span>
                <span className="font-medium">{extractedData.buyer_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-600">PO Number:</span>
                <span className="font-medium">{extractedData.po_number}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-600">Items:</span>
                <span className="font-medium">{extractedData.items?.length || 0}</span>
              </div>
              <div className="flex justify-between border-t pt-2">
                <span className="text-slate-600">Total Amount:</span>
                <span className="font-bold text-lg">₹ {extractedData.total_amount?.toLocaleString('en-IN')}</span>
              </div>
            </div>
            <Button onClick={() => { onSuccess(); onClose(); }} className="w-full">
              Continue
            </Button>
          </div>
        </div>
      </div>
    );
  }

  // Upload form
  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg max-w-md w-full p-6">
        <h3 className="text-xl font-bold font-manrope mb-4">Upload Purchase Order</h3>
        <form onSubmit={handleUpload} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-2">Select PO File (PDF/Image)</label>
            <input
              type="file"
              accept=".pdf,.jpg,.jpeg,.png"
              onChange={(e) => setFile(e.target.files[0])}
              className="w-full px-3 py-2 border border-slate-300 rounded-md"
              required
            />
            <p className="text-xs text-slate-500 mt-2">
              Upload a purchase order document. Our AI will extract all the details for you.
            </p>
          </div>
          <div className="flex gap-3">
            <Button type="submit" disabled={uploading} className="flex-1">
              {uploading ? (
                <>
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                  Extracting Data...
                </>
              ) : (
                <>
                  <Upload className="w-4 h-4 mr-2" />
                  Upload & Extract
                </>
              )}
            </Button>
            <Button type="button" variant="outline" onClick={onClose}>Cancel</Button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Manual PO Modal Component (unchanged - keeping existing code)
const ManualPOModal = ({ onClose, onSuccess }) => {
  const [submitting, setSubmitting] = useState(false);
  const [formData, setFormData] = useState({
    buyer_name: '',
    po_number: '',
    expected_dispatch_date: '',
    payment_terms: '',
    buyer_address: '',
    buyer_contact: '',
    items: [{ item_name: '', quantity: '', unit: 'pcs', rate: '', amount: '' }]
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);

    try {
      await api.post('/omc/purchase-orders', formData);
      toast.success('PO created successfully');
      onSuccess();
    } catch (error) {
      toast.error('Failed to create PO');
    } finally {
      setSubmitting(false);
    }
  };

  const updateItem = (index, field, value) => {
    const items = [...formData.items];
    items[index][field] = value;
    if (field === 'quantity' || field === 'rate') {
      items[index].amount = (parseFloat(items[index].quantity) || 0) * (parseFloat(items[index].rate) || 0);
    }
    setFormData({ ...formData, items });
  };

  const addItem = () => {
    setFormData({
      ...formData,
      items: [...formData.items, { item_name: '', quantity: '', unit: 'pcs', rate: '', amount: '' }]
    });
  };

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4 overflow-y-auto">
      <div className="bg-white rounded-lg max-w-2xl w-full p-6 my-8">
        <h3 className="text-xl font-bold font-manrope mb-4">Create Purchase Order</h3>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Buyer Name *</label>
              <input
                type="text"
                value={formData.buyer_name}
                onChange={(e) => setFormData({ ...formData, buyer_name: e.target.value })}
                className="w-full px-3 py-2 border border-slate-300 rounded-md"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">PO Number *</label>
              <input
                type="text"
                value={formData.po_number}
                onChange={(e) => setFormData({ ...formData, po_number: e.target.value })}
                className="w-full px-3 py-2 border border-slate-300 rounded-md"
                required
              />
            </div>
          </div>

          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Expected Dispatch Date</label>
              <input
                type="date"
                value={formData.expected_dispatch_date}
                onChange={(e) => setFormData({ ...formData, expected_dispatch_date: e.target.value })}
                className="w-full px-3 py-2 border border-slate-300 rounded-md"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Payment Terms</label>
              <input
                type="text"
                value={formData.payment_terms}
                onChange={(e) => setFormData({ ...formData, payment_terms: e.target.value })}
                className="w-full px-3 py-2 border border-slate-300 rounded-md"
                placeholder="e.g., Net 30"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Buyer Address</label>
            <textarea
              value={formData.buyer_address}
              onChange={(e) => setFormData({ ...formData, buyer_address: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-md"
              rows="2"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Buyer Contact</label>
            <input
              type="text"
              value={formData.buyer_contact}
              onChange={(e) => setFormData({ ...formData, buyer_contact: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-md"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-2">Items</label>
            {formData.items.map((item, index) => (
              <div key={index} className="grid grid-cols-12 gap-2 mb-2">
                <input
                  type="text"
                  placeholder="Item Name"
                  value={item.item_name}
                  onChange={(e) => updateItem(index, 'item_name', e.target.value)}
                  className="col-span-4 px-2 py-1.5 border border-slate-300 rounded-md text-sm"
                />
                <input
                  type="number"
                  placeholder="Qty"
                  value={item.quantity}
                  onChange={(e) => updateItem(index, 'quantity', e.target.value)}
                  className="col-span-2 px-2 py-1.5 border border-slate-300 rounded-md text-sm"
                />
                <select
                  value={item.unit}
                  onChange={(e) => updateItem(index, 'unit', e.target.value)}
                  className="col-span-2 px-2 py-1.5 border border-slate-300 rounded-md text-sm"
                >
                  <option value="pcs">Pcs</option>
                  <option value="kg">Kg</option>
                  <option value="ltr">Ltr</option>
                </select>
                <input
                  type="number"
                  placeholder="Rate"
                  value={item.rate}
                  onChange={(e) => updateItem(index, 'rate', e.target.value)}
                  className="col-span-2 px-2 py-1.5 border border-slate-300 rounded-md text-sm"
                />
                <input
                  type="number"
                  placeholder="Amount"
                  value={item.amount}
                  readOnly
                  className="col-span-2 px-2 py-1.5 border border-slate-300 rounded-md text-sm bg-slate-50"
                />
              </div>
            ))}
            <Button type="button" variant="outline" size="sm" onClick={addItem}>
              Add Item
            </Button>
          </div>

          <div className="flex gap-3">
            <Button type="submit" disabled={submitting} className="flex-1">
              {submitting ? 'Creating...' : 'Create PO'}
            </Button>
            <Button type="button" variant="outline" onClick={onClose}>Cancel</Button>
          </div>
        </form>
      </div>
    </div>
  );
};

// EWB Modal (unchanged)
const EWBModal = ({ omcId, invoiceId, onClose, onSuccess }) => {
  const [submitting, setSubmitting] = useState(false);
  const [ewbNumber, setEwbNumber] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);

    try {
      await api.post('/omc/ewb', {
        omc_id: omcId,
        invoice_id: invoiceId,
        ewb_number: ewbNumber
      });
      toast.success('E-Way Bill added');
      onSuccess();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to add E-Way Bill');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg max-w-md w-full p-6">
        <h3 className="text-xl font-bold font-manrope mb-4">Add E-Way Bill</h3>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">E-Way Bill Number *</label>
            <input
              type="text"
              value={ewbNumber}
              onChange={(e) => setEwbNumber(e.target.value)}
              className="w-full px-3 py-2 border border-slate-300 rounded-md"
              placeholder="Enter EWB number"
              required
            />
          </div>
          <div className="flex gap-3">
            <Button type="submit" disabled={submitting} className="flex-1">
              {submitting ? 'Adding...' : 'Add E-Way Bill'}
            </Button>
            <Button type="button" variant="outline" onClick={onClose}>Cancel</Button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Enhanced LR Upload Modal - Two-step process with OCR
const LRUploadModal = ({ omcId, onClose, onSuccess }) => {
  const [step, setStep] = useState('upload'); // 'upload' or 'form'
  const [uploading, setUploading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [file, setFile] = useState(null);
  const [formData, setFormData] = useState({
    lr_number: '',
    lr_date: '',
    vehicle_number: '',
    driver_name: '',
    driver_mobile: '',
    transport_mode: 'Road',
    transporter_name: '',
    origin: '',
    destination: '',
    freight_amount: ''
  });

  const handleFileSelect = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      if (!['application/pdf', 'image/jpeg', 'image/jpg', 'image/png'].includes(selectedFile.type)) {
        toast.error('Please upload PDF, JPG, or PNG only');
        return;
      }
      setFile(selectedFile);
    }
  };

  const handleUpload = async () => {
    if (!file) {
      toast.error('Please select an LR file');
      return;
    }

    setUploading(true);
    const formDataObj = new FormData();
    formDataObj.append('file', file);
    formDataObj.append('omc_id', omcId);

    try {
      const response = await api.post('/omc/lr/extract', formDataObj, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      
      // Pre-fill form with extracted data
      if (response.data.extracted_data) {
        setFormData(prev => ({
          ...prev,
          ...response.data.extracted_data
        }));
      }
      
      setStep('form');
      toast.success('LR document processed successfully');
    } catch (error) {
      console.error('LR upload error:', error);
      toast.error('Failed to process LR. You can still fill the form manually.');
      setStep('form'); // Allow manual entry even if OCR fails
    } finally {
      setUploading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.lr_number || !formData.lr_date) {
      toast.error('LR Number and Date are required');
      return;
    }

    setSubmitting(true);
    
    const data = new FormData();
    data.append('omc_id', omcId);
    data.append('lr_number', formData.lr_number);
    data.append('lr_date', formData.lr_date);
    data.append('vehicle_number', formData.vehicle_number);
    data.append('driver_name', formData.driver_name);
    data.append('driver_mobile', formData.driver_mobile);
    data.append('transport_mode', formData.transport_mode);
    data.append('transporter_name', formData.transporter_name);
    data.append('origin', formData.origin);
    data.append('destination', formData.destination);
    if (formData.freight_amount) data.append('freight_amount', formData.freight_amount);
    if (file) data.append('file', file);

    try {
      await api.post('/omc/lr', data, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      toast.success('LR uploaded successfully');
      onSuccess();
    } catch (error) {
      toast.error('Failed to upload LR');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4 overflow-y-auto">
      <div className="bg-white rounded-lg max-w-2xl w-full p-6 my-8">
        <h3 className="text-xl font-bold font-manrope mb-4">Upload Lorry Receipt</h3>
        
        {step === 'upload' && (
          <div className="space-y-4">
            <div className="border-2 border-dashed border-slate-300 rounded-lg p-8 text-center">
              <Upload className="h-12 w-12 mx-auto text-slate-400 mb-4" />
              <p className="text-sm text-slate-600 mb-4">Upload LR document (PDF, JPG, PNG)</p>
              <input
                type="file"
                accept=".pdf,.jpg,.jpeg,.png"
                onChange={handleFileSelect}
                className="hidden"
                id="lr-file-input"
              />
              <label
                htmlFor="lr-file-input"
                className="inline-block px-4 py-2 bg-slate-100 hover:bg-slate-200 rounded-md cursor-pointer transition-colors"
              >
                Select File
              </label>
              {file && (
                <p className="mt-4 text-sm text-slate-700">
                  Selected: <span className="font-medium">{file.name}</span>
                </p>
              )}
            </div>
            
            <div className="flex gap-3">
              <Button onClick={handleUpload} disabled={!file || uploading} className="flex-1">
                {uploading ? 'Processing...' : 'Upload & Extract'}
              </Button>
              <Button type="button" variant="outline" onClick={() => setStep('form')}>
                Skip & Enter Manually
              </Button>
              <Button type="button" variant="outline" onClick={onClose}>Cancel</Button>
            </div>
          </div>
        )}

        {step === 'form' && (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">LR Number *</label>
                <input
                  type="text"
                  value={formData.lr_number}
                  onChange={(e) => setFormData({ ...formData, lr_number: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-md"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">LR Date *</label>
                <input
                  type="date"
                  value={formData.lr_date}
                  onChange={(e) => setFormData({ ...formData, lr_date: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-md"
                  required
                />
              </div>
            </div>

            <div className="grid md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Vehicle Number *</label>
                <input
                  type="text"
                  value={formData.vehicle_number}
                  onChange={(e) => setFormData({ ...formData, vehicle_number: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-md"
                  placeholder="e.g., MH12AB1234"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Transport Mode *</label>
                <select
                  value={formData.transport_mode}
                  onChange={(e) => setFormData({ ...formData, transport_mode: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-md"
                  required
                >
                  <option value="Road">Road</option>
                  <option value="Rail">Rail</option>
                  <option value="Air">Air</option>
                </select>
              </div>
            </div>

            <div className="grid md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Driver Name *</label>
                <input
                  type="text"
                  value={formData.driver_name}
                  onChange={(e) => setFormData({ ...formData, driver_name: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-md"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Driver Mobile *</label>
                <input
                  type="tel"
                  value={formData.driver_mobile}
                  onChange={(e) => setFormData({ ...formData, driver_mobile: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-md"
                  placeholder="10-digit mobile"
                  pattern="[0-9]{10}"
                  required
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Transporter Name *</label>
              <input
                type="text"
                value={formData.transporter_name}
                onChange={(e) => setFormData({ ...formData, transporter_name: e.target.value })}
                className="w-full px-3 py-2 border border-slate-300 rounded-md"
                required
              />
            </div>

            <div className="grid md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Origin *</label>
                <input
                  type="text"
                  value={formData.origin}
                  onChange={(e) => setFormData({ ...formData, origin: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-md"
                  placeholder="e.g., Mumbai"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Destination *</label>
                <input
                  type="text"
                  value={formData.destination}
                  onChange={(e) => setFormData({ ...formData, destination: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-md"
                  placeholder="e.g., Delhi"
                  required
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Freight Amount (Optional)</label>
              <input
                type="number"
                value={formData.freight_amount}
                onChange={(e) => setFormData({ ...formData, freight_amount: e.target.value })}
                className="w-full px-3 py-2 border border-slate-300 rounded-md"
                placeholder="₹"
              />
            </div>

            <div className="flex gap-3">
              <Button type="submit" disabled={submitting} className="flex-1">
                {submitting ? 'Uploading...' : 'Upload LR'}
              </Button>
              <Button type="button" variant="outline" onClick={() => setStep('upload')}>Back</Button>
              <Button type="button" variant="outline" onClick={onClose}>Cancel</Button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
};

// GRN Dialog Component
const GRNDialog = ({ omc, onClose, onSuccess }) => {
  const [step, setStep] = useState('upload');
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [extractedData, setExtractedData] = useState(null);
  const [formData, setFormData] = useState({
    grn_number: '',
    grn_date: '',
    supplier_name: '',
    po_number: '',
    invoice_number: '',
    received_qty: '',
    accepted_qty: '',
    remarks: ''
  });

  const handleFileSelect = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      if (!['application/pdf', 'image/jpeg', 'image/jpg', 'image/png'].includes(selectedFile.type)) {
        toast.error('Please upload PDF, JPG, or PNG only');
        return;
      }
      setFile(selectedFile);
    }
  };

  const handleUpload = async () => {
    if (!file) {
      toast.error('Please select a GRN file');
      return;
    }

    setUploading(true);
    const formDataObj = new FormData();
    formDataObj.append('file', file);
    formDataObj.append('omc_id', omc.id);

    try {
      const response = await api.post('/omc/grn/upload', formDataObj, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      
      setExtractedData(response.data.extracted_data);
      
      // Pre-fill form with extracted data
      if (response.data.extracted_data) {
        setFormData(prev => ({
          ...prev,
          ...response.data.extracted_data
        }));
      }
      
      setStep('form');
      toast.success('GRN document processed successfully');
    } catch (error) {
      console.error('GRN upload error:', error);
      let errorMsg = 'Failed to upload GRN';
      
      if (error.response?.data) {
        const data = error.response.data;
        if (typeof data.detail === 'string') {
          errorMsg = data.detail;
        } else if (Array.isArray(data.detail)) {
          // Validation error array
          errorMsg = data.detail.map(err => err.msg || JSON.stringify(err)).join(', ');
        } else if (data.message) {
          errorMsg = data.message;
        }
      } else if (error.message) {
        errorMsg = error.message;
      }
      
      toast.error(errorMsg);
    } finally {
      setUploading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    setSubmitting(true);
    try {
      // Prepare data with proper types
      const grnData = {
        omc_id: omc.id,
        grn_number: formData.grn_number || `GRN-${Date.now()}`,
        grn_date: formData.grn_date || new Date().toISOString().split('T')[0],
        supplier_name: formData.supplier_name || null,
        po_number: formData.po_number || null,
        invoice_number: formData.invoice_number || null,
        // Convert to proper types - floats for numbers
        received_qty: formData.received_qty ? parseFloat(formData.received_qty) : null,
        accepted_qty: formData.accepted_qty ? parseFloat(formData.accepted_qty) : null,
        remarks: formData.remarks || null
      };
      
      await api.post('/omc/grn', grnData);
      
      toast.success('GRN completed successfully');
      onSuccess();
    } catch (error) {
      console.error('GRN submission error:', error);
      let errorMsg = 'Failed to submit GRN';
      
      if (error.response?.data) {
        const data = error.response.data;
        if (typeof data.detail === 'string') {
          errorMsg = data.detail;
        } else if (Array.isArray(data.detail)) {
          // Validation error array
          errorMsg = data.detail.map(err => {
            if (typeof err === 'string') return err;
            return err.msg || err.message || JSON.stringify(err);
          }).join(', ');
        } else if (data.message) {
          errorMsg = data.message;
        }
      } else if (error.message) {
        errorMsg = error.message;
      }
      
      toast.error(errorMsg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg shadow-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto">
        <div className="sticky top-0 bg-white border-b border-slate-200 p-6 z-10">
          <h2 className="text-2xl font-bold text-slate-900">
            {step === 'upload' ? 'Upload GRN Document' : 'GRN Details'}
          </h2>
          <p className="text-slate-600 mt-1">
            {step === 'upload' 
              ? 'Upload GRN PDF/Image for automatic data extraction'
              : 'Review and edit extracted GRN data'}
          </p>
        </div>

        <div className="p-6">
          {step === 'upload' ? (
            <div className="space-y-4">
              <div className="border-2 border-dashed border-slate-300 rounded-lg p-8 text-center">
                <FileText className="h-12 w-12 text-slate-400 mx-auto mb-4" />
                <input
                  type="file"
                  id="grn-file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={handleFileSelect}
                  className="hidden"
                />
                <label
                  htmlFor="grn-file"
                  className="cursor-pointer text-primary hover:text-primary/80 font-medium"
                >
                  Click to select GRN document
                </label>
                <p className="text-sm text-slate-500 mt-2">
                  PDF, JPG, or PNG • AI extraction enabled
                </p>
                {file && (
                  <p className="text-sm text-slate-700 mt-4 font-medium">
                    Selected: {file.name}
                  </p>
                )}
              </div>

              <div className="flex gap-3">
                <Button 
                  onClick={handleUpload} 
                  disabled={!file || uploading}
                  className="flex-1"
                >
                  {uploading ? 'Processing...' : 'Upload & Extract'}
                </Button>
                <Button variant="outline" onClick={onClose}>
                  Cancel
                </Button>
              </div>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <p className="text-sm text-slate-600 mb-4">All fields are optional. Fill only what you have.</p>
              
              <div className="grid md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">GRN Number</label>
                  <input
                    type="text"
                    value={formData.grn_number}
                    onChange={(e) => setFormData({ ...formData, grn_number: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-md"
                    placeholder="Auto-generated if empty"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">GRN Date</label>
                  <input
                    type="date"
                    value={formData.grn_date}
                    onChange={(e) => setFormData({ ...formData, grn_date: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-md"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">Supplier Name</label>
                  <input
                    type="text"
                    value={formData.supplier_name}
                    onChange={(e) => setFormData({ ...formData, supplier_name: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-md"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">PO Number</label>
                  <input
                    type="text"
                    value={formData.po_number}
                    onChange={(e) => setFormData({ ...formData, po_number: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-md"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">Invoice Number</label>
                  <input
                    type="text"
                    value={formData.invoice_number}
                    onChange={(e) => setFormData({ ...formData, invoice_number: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-md"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">Received Quantity</label>
                  <input
                    type="number"
                    step="0.01"
                    value={formData.received_qty}
                    onChange={(e) => setFormData({ ...formData, received_qty: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-md"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">Accepted Quantity</label>
                  <input
                    type="number"
                    step="0.01"
                    value={formData.accepted_qty}
                    onChange={(e) => setFormData({ ...formData, accepted_qty: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-md"
                  />
                </div>
                <div className="md:col-span-2">
                  <label className="block text-sm font-medium text-slate-700 mb-1">Remarks</label>
                  <textarea
                    value={formData.remarks}
                    onChange={(e) => setFormData({ ...formData, remarks: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-md"
                    rows="2"
                    placeholder="Any additional notes..."
                  />
                </div>
              </div>

              <div className="flex gap-3 pt-4 border-t border-slate-200">
                <Button type="submit" disabled={submitting} className="flex-1">
                  {submitting ? 'Submitting...' : 'Submit GRN'}
                </Button>
                <Button type="button" variant="outline" onClick={onClose}>
                  Cancel
                </Button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
};

// Payment Reminder Dialog Component

// Payment Modal Component
const PaymentModal = ({ omcId, outstanding, onClose, onSuccess }) => {
  const [submitting, setSubmitting] = useState(false);
  const [formData, setFormData] = useState({
    amount: outstanding || '',
    payment_date: new Date().toISOString().split('T')[0],
    payment_method: 'Bank Transfer',
    reference: ''
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.amount || formData.amount <= 0) {
      toast.error('Please enter a valid payment amount');
      return;
    }

    setSubmitting(true);
    try {
      await api.post('/omc/payment', {
        omc_id: omcId,
        amount: parseFloat(formData.amount),
        payment_date: formData.payment_date,
        payment_method: formData.payment_method,
        reference: formData.reference
      });
      
      toast.success('Payment recorded successfully');
      onSuccess();
    } catch (error) {
      console.error('Payment error:', error);
      toast.error(error.response?.data?.detail || 'Failed to record payment');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg max-w-md w-full p-6">
        <h3 className="text-xl font-bold font-manrope mb-4">Record Payment</h3>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Amount (₹) *
            </label>
            <input
              type="number"
              step="0.01"
              value={formData.amount}
              onChange={(e) => setFormData({ ...formData, amount: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-md"
              placeholder="Enter payment amount"
              required
            />
            {outstanding && (
              <p className="text-sm text-slate-600 mt-1">Outstanding: ₹{outstanding.toLocaleString()}</p>
            )}
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Payment Date *
            </label>
            <input
              type="date"
              value={formData.payment_date}
              onChange={(e) => setFormData({ ...formData, payment_date: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-md"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Payment Method *
            </label>
            <select
              value={formData.payment_method}
              onChange={(e) => setFormData({ ...formData, payment_method: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-md"
              required
            >
              <option value="Bank Transfer">Bank Transfer</option>
              <option value="Cash">Cash</option>
              <option value="Cheque">Cheque</option>
              <option value="UPI">UPI</option>
              <option value="Credit Card">Credit Card</option>
              <option value="Debit Card">Debit Card</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Reference / Transaction ID
            </label>
            <input
              type="text"
              value={formData.reference}
              onChange={(e) => setFormData({ ...formData, reference: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-md"
              placeholder="e.g., TXN123456"
            />
          </div>

          <div className="flex gap-3">
            <Button type="submit" disabled={submitting} className="flex-1">
              {submitting ? 'Recording...' : 'Record Payment'}
            </Button>
            <Button type="button" variant="outline" onClick={onClose}>
              Cancel
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};

const PaymentReminderDialog = ({ omc, onClose, onSuccess }) => {
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    customer_phone: '',
    pending_amount: omc.outstanding_amount || 0,
    calls_per_day: 3,
    start_date: new Date().toISOString().split('T')[0],
    end_date: '',
    enabled: true
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.start_date) {
      toast.error('Start date is required');
      return;
    }

    if (!formData.customer_phone) {
      toast.error('Customer phone number is required');
      return;
    }

    // Validate phone number format
    const phoneRegex = /^\+?[1-9]\d{9,14}$/;
    if (!phoneRegex.test(formData.customer_phone.replace(/[\s-]/g, ''))) {
      toast.error('Please enter a valid phone number (e.g., +919876543210)');
      return;
    }

    if (!formData.pending_amount || formData.pending_amount <= 0) {
      toast.error('Pending amount must be greater than 0');
      return;
    }

    setLoading(true);
    try {
      await api.post('/omc/payment-reminder', {
        omc_id: omc.id,
        customer_phone: formData.customer_phone.replace(/[\s-]/g, ''), // Remove spaces/dashes
        pending_amount: parseFloat(formData.pending_amount),
        calls_per_day: parseInt(formData.calls_per_day),
        start_date: formData.start_date,
        end_date: formData.end_date || null,
        enabled: formData.enabled
      });
      
      toast.success('IVR payment reminder configured successfully! Calls will go to ' + formData.customer_phone);
      onSuccess();
    } catch (error) {
      console.error('Payment reminder error:', error);
      let errorMsg = 'Failed to configure reminder';
      
      if (error.response?.data) {
        const data = error.response.data;
        if (typeof data.detail === 'string') {
          errorMsg = data.detail;
        } else if (Array.isArray(data.detail)) {
          errorMsg = data.detail.map(err => err.msg || JSON.stringify(err)).join(', ');
        } else if (data.message) {
          errorMsg = data.message;
        }
      } else if (error.message) {
        errorMsg = error.message;
      }
      
      toast.error(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg shadow-xl max-w-lg w-full">
        <div className="border-b border-slate-200 p-6">
          <h2 className="text-2xl font-bold text-slate-900">Set Payment Reminder</h2>
          <p className="text-slate-600 mt-1">
            Configure automated IVR payment reminder calls
          </p>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <h3 className="font-medium text-blue-900 mb-2">Order Details</h3>
            <div className="space-y-1 text-sm text-blue-800">
              <p><strong>PO Number:</strong> {omc.po_number || 'N/A'}</p>
              <p><strong>Outstanding Amount:</strong> ₹{omc.outstanding_amount?.toLocaleString('en-IN')}</p>
              <p><strong>Status:</strong> Part Paid</p>
            </div>
          </div>

          <div className="bg-amber-50 border border-amber-200 rounded-lg p-4">
            <div className="flex items-start gap-2">
              <MessageSquare className="h-5 w-5 text-amber-600 mt-0.5 flex-shrink-0" />
              <div className="text-sm text-amber-800">
                <strong>IVR calls will be made to the configured phone number</strong>
                <p className="mt-1">Enter the customer's phone number below to receive payment reminders</p>
              </div>
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Customer Phone Number <span className="text-red-500">*</span>
            </label>
            <input
              type="tel"
              required
              placeholder="+919876543210 or 9876543210"
              value={formData.customer_phone}
              onChange={(e) => setFormData({ ...formData, customer_phone: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            />
            <p className="text-xs text-slate-500 mt-1">
              Include country code (e.g., +91 for India). IVR calls will be made to this number.
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Pending Amount <span className="text-red-500">*</span>
            </label>
            <input
              type="number"
              step="0.01"
              required
              value={formData.pending_amount}
              onChange={(e) => setFormData({ ...formData, pending_amount: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            />
            <p className="text-xs text-slate-500 mt-1">
              Amount to be collected from customer
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Calls Per Day
            </label>
            <select
              value={formData.calls_per_day}
              onChange={(e) => setFormData({ ...formData, calls_per_day: parseInt(e.target.value) })}
              className="w-full px-3 py-2 border border-slate-300 rounded-md"
            >
              <option value={1}>1 call per day</option>
              <option value={3}>3 calls per day</option>
              <option value={5}>5 calls per day</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Start Date <span className="text-red-500">*</span>
            </label>
            <input
              type="date"
              required
              value={formData.start_date}
              onChange={(e) => setFormData({ ...formData, start_date: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-md"
            />
            <p className="text-xs text-slate-500 mt-1">
              Calls will start from this date
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              End Date (Optional)
            </label>
            <input
              type="date"
              value={formData.end_date}
              onChange={(e) => setFormData({ ...formData, end_date: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-md"
            />
            <p className="text-xs text-slate-500 mt-1">
              Leave empty for no end date (will stop when payment is completed)
            </p>
          </div>

          <div className="bg-slate-50 border border-slate-200 rounded-lg p-4">
            <h4 className="font-medium text-slate-900 mb-2">IVR Call Script</h4>
            <p className="text-sm text-slate-700 italic">
              "Hi, I am calling from [Your Business Name]. 
              Your payment amount of ₹{omc.outstanding_amount?.toLocaleString('en-IN')} is pending. 
              The due date has passed. Please pay the pending amount. Thank you."
            </p>
          </div>

          <div className="flex gap-3 pt-4 border-t border-slate-200">
            <Button type="submit" disabled={loading} className="flex-1">
              {loading ? 'Configuring...' : 'Configure Reminder'}
            </Button>
            <Button type="button" variant="outline" onClick={onClose}>
              Cancel
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default OMC;