import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Plus, Receipt, Trash2, Eye } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../components/ui/dialog';
import ProductSelector from '../components/ProductSelector';
import { api } from '../contexts/AuthContext';
import { toast } from 'sonner';

const Invoices = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [invoices, setInvoices] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [omcId, setOmcId] = useState(null);
  const [formData, setFormData] = useState({
    customer_name: '',
    customer_email: '',
    customer_gstin: '',
    customer_address: '',
    items: [{ product_name: '', quantity: 1, rate: 0, amount: 0 }],
    notes: ''
  });

  useEffect(() => {
    fetchInvoices();
    fetchCustomers();
    
    // Check if creating invoice from PO
    const params = new URLSearchParams(location.search);
    const poId = params.get('createFromPO');
    const omcIdParam = params.get('omcId');
    
    if (poId && omcIdParam) {
      setOmcId(omcIdParam);
      loadPOData(poId);
      setShowCreate(true);
    }
  }, [location]);

  const loadPOData = async (poId) => {
    try {
      const response = await api.get(`/omc/purchase-orders/${poId}`);
      const po = response.data;
      
      setFormData({
        customer_name: po.buyer_name || '',
        customer_gstin: '',
        customer_address: po.buyer_address || '',
        items: po.items.map(item => ({
          product_name: item.item_name,
          quantity: item.quantity,
          unit: item.unit,
          rate: item.rate,
          amount: item.amount
        })),
        notes: `From PO: ${po.po_number}`
      });
    } catch (error) {
      toast.error('Failed to load PO data');
    }
  };

  const fetchInvoices = async () => {
    try {
      const response = await api.get('/invoices');
      setInvoices(response.data);
    } catch (error) {
      toast.error('Failed to load invoices');
    } finally {
      setLoading(false);
    }
  };

  const fetchCustomers = async () => {
    try {
      const response = await api.get('/customers');
      setCustomers(response.data);
    } catch (error) {
      console.error('Failed to load customers');
    }
  };

  const handleAddItem = () => {
    setFormData({
      ...formData,
      items: [...formData.items, { product_name: '', quantity: 1, rate: 0, amount: 0 }]
    });
  };

  const handleItemChange = (index, field, value) => {
    const newItems = [...formData.items];
    newItems[index][field] = value;
    
    if (field === 'quantity' || field === 'rate') {
      const qty = parseFloat(newItems[index].quantity) || 0;
      const rate = parseFloat(newItems[index].rate) || 0;
      newItems[index].amount = qty * rate;
    }
    
    setFormData({ ...formData, items: newItems });
  };

  const handleRemoveItem = (index) => {
    const newItems = formData.items.filter((_, i) => i !== index);
    setFormData({ ...formData, items: newItems });
  };

  const handleSubmit = async () => {
    if (!formData.customer_name || !formData.customer_email || formData.items.length === 0) {
      toast.error('Please fill in customer name, email and add at least one item');
      return;
    }

    // GST is always mandatory for invoice creation
    if (!formData.customer_gstin) {
      toast.error('GSTIN is required for invoice creation');
      return;
    }

    try {
      // If creating from OMC, use OMC invoice creation endpoint
      if (omcId) {
        const invoiceData = {
          omc_id: omcId,
          customer_name: formData.customer_name,
          customer_gstin: formData.customer_gstin,
          customer_address: formData.customer_address,
          items: formData.items,
          notes: formData.notes
        };
        await api.post('/omc/invoice', invoiceData);
        toast.success('Invoice created and linked to order');
        navigate('/omc');
      } else {
        // Regular invoice creation
        await api.post('/invoices', formData);
        toast.success('Invoice created successfully');
        fetchInvoices();
      }
      
      setShowCreate(false);
      setOmcId(null);
      setFormData({
        customer_name: '',
        customer_gstin: '',
        customer_address: '',
        items: [{ product_name: '', quantity: 1, rate: 0, amount: 0 }],
        notes: ''
      });
    } catch (error) {
      toast.error('Failed to create invoice');
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
      </div>
    );
  }

  const totalQuantity = formData.items.reduce((sum, item) => sum + parseFloat(item.quantity || 0), 0);
  const showGSTIN = true; // Always show GSTIN field

  return (
    <div data-testid="invoices-page" className="space-y-4 md:space-y-8 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold font-manrope text-slate-900">Invoices</h1>
          <p className="mt-1 md:mt-2 text-sm md:text-base text-slate-600">Create and manage GST invoices</p>
        </div>
        <Button
          data-testid="create-invoice-btn"
          onClick={() => setShowCreate(true)}
          className="bg-primary hover:bg-primary/90 w-full sm:w-auto text-sm md:text-base"
        >
          <Plus className="h-4 w-4 mr-2" />
          New Invoice
        </Button>
      </div>

      {invoices.length > 0 ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 md:gap-4">
          {invoices.map((invoice) => (
            <div
              key={invoice.id}
              data-testid={`invoice-card-${invoice.id}`}
              onClick={() => navigate(`/invoices/${invoice.id}`)}
              className="bg-white rounded-lg border border-slate-200 p-3 md:p-4 hover:shadow-md hover:border-primary-300 transition-all cursor-pointer"
            >
              <div className="flex items-start justify-between mb-2 md:mb-3">
                <div className="h-8 w-8 md:h-10 md:w-10 rounded-md bg-primary-100 flex items-center justify-center">
                  <Receipt className="h-4 w-4 md:h-5 md:w-5 text-primary" />
                </div>
                <span className="text-xs font-medium text-slate-500">
                  {new Date(invoice.invoice_date).toLocaleDateString('en-IN')}
                </span>
              </div>
              <h3 className="font-semibold text-sm md:text-base text-slate-900 mb-1 truncate">{invoice.invoice_number}</h3>
              <p className="text-xs md:text-sm text-slate-600 mb-2 truncate">{invoice.customer_name}</p>
              <div className="flex items-center justify-between pt-2 md:pt-3 border-t border-slate-100">
                <span className="text-xs text-slate-500">
                  {invoice.items.length} item(s)
                </span>
                <span className="text-base md:text-lg font-bold font-manrope text-primary tabular-nums">
                  ₹{invoice.total_amount.toLocaleString('en-IN')}
                </span>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="text-center py-12 bg-white rounded-lg border border-slate-200">
          <Receipt className="h-12 w-12 text-slate-300 mx-auto mb-4" />
          <p className="text-slate-600">No invoices yet</p>
          <Button
            data-testid="create-first-invoice-btn"
            onClick={() => setShowCreate(true)}
            className="mt-4 bg-primary hover:bg-primary/90"
          >
            Create Your First Invoice
          </Button>
        </div>
      )}

      {/* Create Invoice Dialog */}
      <Dialog open={showCreate} onOpenChange={setShowCreate}>
        <DialogContent className="max-w-[95vw] sm:max-w-2xl md:max-w-4xl max-h-[90vh] overflow-y-auto" data-testid="create-invoice-dialog">
          <DialogHeader>
            <DialogTitle className="text-lg md:text-2xl font-bold font-manrope">Create Invoice</DialogTitle>
          </DialogHeader>
          
          <div className="space-y-3 md:space-y-6 mt-4">
            {/* Customer Details */}
            <div className="space-y-2 md:space-y-4">
              <h3 className="font-semibold text-sm md:text-base text-slate-900">Customer Details</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2 md:gap-4">
                <div>
                  <Label htmlFor="customer_name" className="text-xs md:text-sm">Customer Name *</Label>
                  <Input
                    id="customer_name"
                    data-testid="customer-name-input"
                    value={formData.customer_name}
                    onChange={(e) => setFormData({...formData, customer_name: e.target.value})}
                    placeholder="Enter customer name"
                    className="text-sm h-9 md:h-10"
                  />
                </div>
                <div>
                  <Label htmlFor="customer_email" className="text-xs md:text-sm">Customer Email *</Label>
                  <Input
                    id="customer_email"
                    data-testid="customer-email-input"
                    type="email"
                    value={formData.customer_email}
                    onChange={(e) => setFormData({...formData, customer_email: e.target.value})}
                    placeholder="customer@example.com"
                    required
                    className="text-sm h-9 md:h-10"
                  />
                </div>
                {showGSTIN && (
                  <div>
                    <Label htmlFor="customer_gstin" className="text-xs md:text-sm">Customer GSTIN *</Label>
                    <Input
                      id="customer_gstin"
                      data-testid="customer-gstin-input"
                      value={formData.customer_gstin}
                      onChange={(e) => setFormData({...formData, customer_gstin: e.target.value})}
                      placeholder="Enter GSTIN (mandatory)"
                      required
                      className="text-sm h-9 md:h-10"
                    />
                  </div>
                )}
              </div>
              <div>
                <Label htmlFor="customer_address" className="text-xs md:text-sm">Customer Address</Label>
                <Textarea
                  id="customer_address"
                  data-testid="customer-address-input"
                  value={formData.customer_address}
                  onChange={(e) => setFormData({...formData, customer_address: e.target.value})}
                  placeholder="Enter customer address"
                  rows={2}
                  className="text-sm"
                />
              </div>
            </div>

            {/* Items */}
            <div className="space-y-3 md:space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="font-semibold text-sm md:text-base text-slate-900">Items</h3>
                <Button
                  data-testid="add-item-btn"
                  onClick={handleAddItem}
                  size="sm"
                  variant="outline"
                  className="text-xs md:text-sm h-8 md:h-9"
                >
                  <Plus className="h-3 w-3 md:h-4 md:w-4 mr-1" />
                  Add Item
                </Button>
              </div>
              
              {formData.items.map((item, index) => (
                <div key={index} className="border border-slate-200 rounded-lg p-3 md:p-4">
                  <div className="grid gap-3 md:gap-4">
                    <div>
                      <Label className="text-xs md:text-sm">Product Name *</Label>
                      <ProductSelector
                        value={item.product_name}
                        onChange={(value) => handleItemChange(index, 'product_name', value)}
                        onSelect={(productData) => {
                          handleItemChange(index, 'product_name', productData.product_name);
                          handleItemChange(index, 'rate', productData.rate);
                          const newAmount = item.quantity * productData.rate;
                          handleItemChange(index, 'amount', newAmount);
                        }}
                      />
                    </div>
                    <div className="grid grid-cols-3 gap-2 md:gap-4">
                      <div>
                        <Label className="text-xs md:text-sm">Quantity *</Label>
                        <Input
                          data-testid={`item-quantity-${index}`}
                          type="number"
                          value={item.quantity}
                          onChange={(e) => handleItemChange(index, 'quantity', e.target.value)}
                          min="0"
                          step="0.01"
                          className="text-sm h-9 md:h-10"
                        />
                      </div>
                      <div>
                        <Label className="text-xs md:text-sm">Rate (₹) *</Label>
                        <Input
                          data-testid={`item-rate-${index}`}
                          type="number"
                          value={item.rate}
                          onChange={(e) => handleItemChange(index, 'rate', e.target.value)}
                          min="0"
                          step="0.01"
                          className="text-sm h-9 md:h-10"
                        />
                      </div>
                      <div>
                        <Label className="text-xs md:text-sm">Amount (₹)</Label>
                        <Input
                          value={item.amount.toFixed(2)}
                          readOnly
                          className="bg-slate-50 text-sm h-9 md:h-10"
                        />
                      </div>
                    </div>
                    {formData.items.length > 1 && (
                      <Button
                        data-testid={`remove-item-${index}`}
                        onClick={() => handleRemoveItem(index)}
                        size="sm"
                        variant="ghost"
                        className="text-red-600 hover:text-red-700 hover:bg-red-50 w-fit text-xs md:text-sm"
                      >
                        <Trash2 className="h-3 w-3 md:h-4 md:w-4 mr-1" />
                        Remove
                      </Button>
                    )}
                  </div>
                </div>
              ))}
              
              {showGSTIN && (
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-2 md:p-3">
                  <p className="text-xs md:text-sm text-blue-800">
                    ℹ️ GSTIN is mandatory for all GST-compliant invoices in India.
                  </p>
                </div>
              )}
            </div>

            {/* Notes */}
            <div>
              <Label htmlFor="notes" className="text-xs md:text-sm">Notes</Label>
              <Textarea
                id="notes"
                data-testid="invoice-notes-input"
                value={formData.notes}
                onChange={(e) => setFormData({...formData, notes: e.target.value})}
                placeholder="Add any additional notes"
                rows={2}
                className="text-sm"
              />
            </div>

            {/* Actions */}
            <div className="flex flex-col sm:flex-row gap-2 md:gap-3 justify-end pt-3 md:pt-4 border-t border-slate-200">
              <Button
                data-testid="cancel-invoice-btn"
                onClick={() => setShowCreate(false)}
                variant="outline"
                className="w-full sm:w-auto text-sm md:text-base"
              >
                Cancel
              </Button>
              <Button
                data-testid="save-invoice-btn"
                onClick={handleSubmit}
                className="bg-primary hover:bg-primary/90 w-full sm:w-auto text-sm md:text-base"
              >
                Create Invoice
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default Invoices;