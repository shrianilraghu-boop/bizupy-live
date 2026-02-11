import React, { useState, useEffect, useCallback } from 'react';
import { Download, FileSpreadsheet, Upload, FileText, Plus, X } from 'lucide-react';
import { useDropzone } from 'react-dropzone';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../components/ui/dialog';
import { api } from '../contexts/AuthContext';
import { toast } from 'sonner';
import UpgradeModal from '../components/UpgradeModal';

const Ledger = () => {
  const [ledger, setLedger] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showUploadDialog, setShowUploadDialog] = useState(false);
  const [showManualDialog, setShowManualDialog] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [showUpgradeModal, setShowUpgradeModal] = useState(false);
  const [upgradeFeature, setUpgradeFeature] = useState('bill_upload');
  const [manualEntry, setManualEntry] = useState({
    entry_type: 'purchase',
    invoice_number: '',
    date: new Date().toISOString().split('T')[0],
    party_name: '',
    gstin: '',
    amount: '',
    cgst: '',
    sgst: '',
    igst: '',
    description: ''
  });

  useEffect(() => {
    fetchLedger();
  }, []);

  const fetchLedger = async () => {
    try {
      const response = await api.get('/ledger');
      setLedger(response.data.entries || []);
    } catch (error) {
      toast.error('Failed to load ledger');
    } finally {
      setLoading(false);
    }
  };

  const handleExport = async () => {
    try {
      const response = await api.get('/ledger/export?format=xlsx', {
        responseType: 'blob'
      });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'ledger.xlsx');
      document.body.appendChild(link);
      link.click();
      link.remove();
      toast.success('Ledger exported successfully');
    } catch (error) {
      toast.error('Failed to export ledger');
    }
  };

  const onDrop = useCallback(async (acceptedFiles) => {
    const file = acceptedFiles[0];
    if (!file) return;

    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await api.post('/bills/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      toast.success('Bill uploaded and processed successfully!');
      setShowUploadDialog(false);
      fetchLedger(); // Refresh ledger after bill upload
    } catch (error) {
      // Handle upgrade required errors properly
      if (error.response?.status === 403 || error.response?.status === 429) {
        const errorDetail = error.response?.data?.detail;
        
        // Check if detail is an object (from our backend)
        if (typeof errorDetail === 'object' && errorDetail !== null) {
          const message = errorDetail.message || 'Upgrade required';
          toast.error(message, { duration: 4000 });
          
          // Show upgrade modal if upgrade required
          if (errorDetail.upgrade_required) {
            setShowUploadDialog(false);
            setUpgradeFeature('bill_upload');
            setShowUpgradeModal(true);
          }
        } else {
          // Fallback for string error messages
          toast.error(errorDetail || 'Upload limit reached');
        }
      } else {
        const errorMsg = error.response?.data?.detail || 'Failed to upload bill';
        toast.error(typeof errorMsg === 'string' ? errorMsg : 'Failed to upload bill');
      }
    } finally {
      setUploading(false);
    }
  }, []);

  const handleManualSubmit = async (e) => {
    e.preventDefault();
    
    try {
      // Create a manual ledger entry
      const entryData = {
        ...manualEntry,
        amount: parseFloat(manualEntry.amount) || 0,
        cgst: parseFloat(manualEntry.cgst) || 0,
        sgst: parseFloat(manualEntry.sgst) || 0,
        igst: parseFloat(manualEntry.igst) || 0,
        total_amount: parseFloat(manualEntry.amount) + 
                     parseFloat(manualEntry.cgst || 0) + 
                     parseFloat(manualEntry.sgst || 0) + 
                     parseFloat(manualEntry.igst || 0)
      };

      await api.post('/ledger/manual-entry', entryData);
      toast.success('Ledger entry added successfully!');
      setShowManualDialog(false);
      setManualEntry({
        entry_type: 'purchase',
        invoice_number: '',
        date: new Date().toISOString().split('T')[0],
        party_name: '',
        gstin: '',
        amount: '',
        cgst: '',
        sgst: '',
        igst: '',
        description: ''
      });
      fetchLedger();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || 'Failed to add entry';
      toast.error(typeof errorMsg === 'string' ? errorMsg : 'Failed to add entry');
    }
  };

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'image/jpeg': ['.jpg', '.jpeg'],
      'image/png': ['.png'],
      'application/pdf': ['.pdf']
    },
    maxFiles: 1,
    disabled: uploading
  });

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div data-testid="ledger-page" className="space-y-8 animate-fade-in">
      {/* Upgrade Modal */}
      <UpgradeModal
        isOpen={showUpgradeModal}
        onClose={() => setShowUpgradeModal(false)}
        feature={upgradeFeature}
        currentPlan={0}
      />

      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-3xl font-bold font-manrope text-slate-900">Bills & Ledger</h1>
          <p className="mt-2 text-slate-600">Your complete transaction history</p>
        </div>
        <div className="mt-4 sm:mt-0 flex gap-3">
          <Button
            data-testid="upload-bill-btn"
            onClick={() => setShowUploadDialog(true)}
            className="bg-primary hover:bg-primary/90"
          >
            <Upload className="h-4 w-4 mr-2" />
            Upload Bill
          </Button>
          <Button
            data-testid="manual-entry-btn"
            onClick={() => setShowManualDialog(true)}
            variant="outline"
          >
            <Plus className="h-4 w-4 mr-2" />
            Manual Entry
          </Button>
          <Button
            data-testid="export-excel-btn"
            onClick={handleExport}
            variant="outline"
          >
            <Download className="h-4 w-4 mr-2" />
            Export to Excel
          </Button>
        </div>
      </div>

      {ledger.length > 0 ? (
        <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200">
              <thead className="bg-slate-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-semibold text-slate-700 uppercase tracking-wider">
                    Date
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold text-slate-700 uppercase tracking-wider">
                    Customer
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold text-slate-700 uppercase tracking-wider">
                    Invoice No
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-semibold text-slate-700 uppercase tracking-wider">
                    Subtotal
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-semibold text-slate-700 uppercase tracking-wider">
                    CGST
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-semibold text-slate-700 uppercase tracking-wider">
                    SGST
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-semibold text-slate-700 uppercase tracking-wider">
                    IGST
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-semibold text-slate-700 uppercase tracking-wider">
                    Total
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-slate-200">
                {ledger.map((entry, index) => (
                  <tr key={index} className="hover:bg-slate-50 transition-colors">
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-900">
                      {new Date(entry.date).toLocaleDateString('en-IN')}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-900">
                      {entry.customer}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-900">
                      {entry.invoice_number}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-900 text-right tabular-nums">
                      ₹{(entry.subtotal || 0).toLocaleString('en-IN')}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-600 text-right tabular-nums">
                      ₹{(entry.cgst || 0).toLocaleString('en-IN')}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-600 text-right tabular-nums">
                      ₹{(entry.sgst || 0).toLocaleString('en-IN')}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-600 text-right tabular-nums">
                      ₹{(entry.igst || 0).toLocaleString('en-IN')}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-semibold text-slate-900 text-right tabular-nums">
                      ₹{(entry.total_amount || 0).toLocaleString('en-IN')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="text-center py-12 bg-white rounded-lg border border-slate-200">
          <FileSpreadsheet className="h-12 w-12 text-slate-300 mx-auto mb-4" />
          <p className="text-slate-600">No transactions yet</p>
          <p className="text-sm text-slate-500 mt-2">Upload bills to see them in your ledger</p>
        </div>
      )}

      {/* Upload Bill Dialog */}
      <Dialog open={showUploadDialog} onOpenChange={setShowUploadDialog}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Upload Bill</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div
              {...getRootProps()}
              className={`
                border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors
                ${isDragActive ? 'border-primary bg-primary/5' : 'border-slate-300 hover:border-primary'}
                ${uploading ? 'opacity-50 cursor-not-allowed' : ''}
              `}
            >
              <input {...getInputProps()} />
              {uploading ? (
                <div className="flex flex-col items-center">
                  <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
                  <p className="mt-4 text-sm text-slate-600">Processing bill...</p>
                </div>
              ) : (
                <div className="flex flex-col items-center">
                  <FileText className="h-12 w-12 text-slate-400 mb-4" />
                  {isDragActive ? (
                    <p className="text-slate-600">Drop the bill here...</p>
                  ) : (
                    <>
                      <p className="text-slate-600 mb-2">
                        Drag & drop a bill here, or click to select
                      </p>
                      <p className="text-xs text-slate-500">
                        Supports JPG, PNG, PDF • AI extraction enabled
                      </p>
                    </>
                  )}
                </div>
              )}
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* Manual Entry Dialog */}
      <Dialog open={showManualDialog} onOpenChange={setShowManualDialog}>
        <DialogContent className="sm:max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Manual Ledger Entry</DialogTitle>
          </DialogHeader>
          <form onSubmit={handleManualSubmit} className="space-y-4">
            {/* Entry Type */}
            <div>
              <Label htmlFor="entry_type">Entry Type</Label>
              <select
                id="entry_type"
                value={manualEntry.entry_type}
                onChange={(e) => setManualEntry({...manualEntry, entry_type: e.target.value})}
                className="w-full mt-1 px-3 py-2 border border-slate-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary"
                required
              >
                <option value="purchase">Purchase</option>
                <option value="sale">Sale</option>
              </select>
            </div>

            {/* Basic Details */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label htmlFor="invoice_number">Invoice Number *</Label>
                <Input
                  id="invoice_number"
                  value={manualEntry.invoice_number}
                  onChange={(e) => setManualEntry({...manualEntry, invoice_number: e.target.value})}
                  placeholder="INV-001"
                  required
                />
              </div>
              <div>
                <Label htmlFor="date">Date *</Label>
                <Input
                  id="date"
                  type="date"
                  value={manualEntry.date}
                  onChange={(e) => setManualEntry({...manualEntry, date: e.target.value})}
                  required
                />
              </div>
            </div>

            {/* Party Details */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label htmlFor="party_name">Party Name *</Label>
                <Input
                  id="party_name"
                  value={manualEntry.party_name}
                  onChange={(e) => setManualEntry({...manualEntry, party_name: e.target.value})}
                  placeholder="Company Name"
                  required
                />
              </div>
              <div>
                <Label htmlFor="gstin">GSTIN</Label>
                <Input
                  id="gstin"
                  value={manualEntry.gstin}
                  onChange={(e) => setManualEntry({...manualEntry, gstin: e.target.value})}
                  placeholder="22AAAAA0000A1Z5"
                />
              </div>
            </div>

            {/* Amount Details */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label htmlFor="amount">Base Amount *</Label>
                <Input
                  id="amount"
                  type="number"
                  step="0.01"
                  value={manualEntry.amount}
                  onChange={(e) => setManualEntry({...manualEntry, amount: e.target.value})}
                  placeholder="10000"
                  required
                />
              </div>
              <div>
                <Label htmlFor="cgst">CGST</Label>
                <Input
                  id="cgst"
                  type="number"
                  step="0.01"
                  value={manualEntry.cgst}
                  onChange={(e) => setManualEntry({...manualEntry, cgst: e.target.value})}
                  placeholder="900"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label htmlFor="sgst">SGST</Label>
                <Input
                  id="sgst"
                  type="number"
                  step="0.01"
                  value={manualEntry.sgst}
                  onChange={(e) => setManualEntry({...manualEntry, sgst: e.target.value})}
                  placeholder="900"
                />
              </div>
              <div>
                <Label htmlFor="igst">IGST</Label>
                <Input
                  id="igst"
                  type="number"
                  step="0.01"
                  value={manualEntry.igst}
                  onChange={(e) => setManualEntry({...manualEntry, igst: e.target.value})}
                  placeholder="1800"
                />
              </div>
            </div>

            {/* Description */}
            <div>
              <Label htmlFor="description">Description</Label>
              <textarea
                id="description"
                value={manualEntry.description}
                onChange={(e) => setManualEntry({...manualEntry, description: e.target.value})}
                placeholder="Additional notes..."
                className="w-full mt-1 px-3 py-2 border border-slate-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary"
                rows={3}
              />
            </div>

            {/* Total Display */}
            <div className="bg-slate-50 p-4 rounded-md">
              <div className="flex justify-between items-center">
                <span className="font-semibold text-slate-700">Total Amount:</span>
                <span className="text-xl font-bold text-slate-900">
                  ₹ {(
                    parseFloat(manualEntry.amount || 0) +
                    parseFloat(manualEntry.cgst || 0) +
                    parseFloat(manualEntry.sgst || 0) +
                    parseFloat(manualEntry.igst || 0)
                  ).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                </span>
              </div>
            </div>

            {/* Actions */}
            <div className="flex gap-3 pt-4">
              <Button type="submit" className="flex-1">
                Add Entry
              </Button>
              <Button type="button" variant="outline" onClick={() => setShowManualDialog(false)}>
                Cancel
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default Ledger;