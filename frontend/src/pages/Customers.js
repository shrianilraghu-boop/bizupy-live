import React, { useState, useEffect } from 'react';
import { Plus, Users, Edit, Trash2, Search, FileText } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../components/ui/dialog';
import { api } from '../contexts/AuthContext';
import { toast } from 'sonner';

const Customers = () => {
  const navigate = useNavigate();
  const [customers, setCustomers] = useState([]);
  const [filteredCustomers, setFilteredCustomers] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [showDialog, setShowDialog] = useState(false);
  const [editMode, setEditMode] = useState(false);
  const [selectedCustomer, setSelectedCustomer] = useState(null);
  const [formData, setFormData] = useState({
    name: '',
    gstin: '',
    email: '',
    phone: '',
    address: ''
  });

  useEffect(() => {
    fetchCustomers();
  }, []);

  useEffect(() => {
    // Filter customers based on search query
    if (searchQuery.trim() === '') {
      setFilteredCustomers(customers);
    } else {
      const filtered = customers.filter(customer =>
        customer.name.toLowerCase().includes(searchQuery.toLowerCase())
      );
      setFilteredCustomers(filtered);
    }
  }, [searchQuery, customers]);

  const fetchCustomers = async () => {
    try {
      const response = await api.get('/customers');
      setCustomers(response.data);
      setFilteredCustomers(response.data);
    } catch (error) {
      toast.error('Failed to load customers');
    } finally {
      setLoading(false);
    }
  };

  const handleViewLedger = (customer) => {
    navigate(`/customers/${customer.id}/ledger`);
  };

  const handleSubmit = async () => {
    if (!formData.name) {
      toast.error('Customer name is required');
      return;
    }

    try {
      if (editMode) {
        await api.put(`/customers/${selectedCustomer.id}`, formData);
        toast.success('Customer updated successfully');
      } else {
        await api.post('/customers', formData);
        toast.success('Customer added successfully');
      }
      setShowDialog(false);
      fetchCustomers();
      resetForm();
    } catch (error) {
      toast.error(`Failed to ${editMode ? 'update' : 'add'} customer`);
    }
  };

  const handleEdit = (customer) => {
    setSelectedCustomer(customer);
    setFormData({
      name: customer.name,
      gstin: customer.gstin || '',
      email: customer.email || '',
      phone: customer.phone || '',
      address: customer.address || ''
    });
    setEditMode(true);
    setShowDialog(true);
  };

  const handleDelete = async (customerId) => {
    if (!window.confirm('Are you sure you want to delete this customer?')) return;

    try {
      await api.delete(`/customers/${customerId}`);
      setCustomers(customers.filter(c => c.id !== customerId));
      toast.success('Customer deleted successfully');
    } catch (error) {
      toast.error('Failed to delete customer');
    }
  };

  const resetForm = () => {
    setFormData({ name: '', gstin: '', email: '', phone: '', address: '' });
    setEditMode(false);
    setSelectedCustomer(null);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div data-testid="customers-page" className="space-y-4 md:space-y-8 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold font-manrope text-slate-900">Customers</h1>
          <p className="mt-1 md:mt-2 text-sm md:text-base text-slate-600">Manage your customer database and view ledgers</p>
        </div>
        <Button
          data-testid="add-customer-btn"
          onClick={() => {
            resetForm();
            setShowDialog(true);
          }}
          className="bg-primary hover:bg-primary/90 w-full sm:w-auto text-sm md:text-base"
        >
          <Plus className="h-4 w-4 mr-2" />
          Add Customer
        </Button>
      </div>

      {/* Search Bar */}
      {customers.length > 0 && (
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-slate-400" />
          <Input
            data-testid="customer-search"
            type="text"
            placeholder="Search customers by name..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-10 w-full text-sm md:text-base"
          />
        </div>
      )}

      {filteredCustomers.length > 0 ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 md:gap-4">
          {filteredCustomers.map((customer) => (
            <div
              key={customer.id}
              data-testid={`customer-card-${customer.id}`}
              onClick={() => handleViewLedger(customer)}
              className="bg-white rounded-lg border border-slate-200 p-4 md:p-6 hover:shadow-lg transition-all cursor-pointer hover:border-primary-300"
            >
              <div className="flex items-start justify-between mb-3 md:mb-4">
                <div className="h-10 w-10 md:h-12 md:w-12 rounded-full bg-primary-100 flex items-center justify-center flex-shrink-0">
                  <span className="text-base md:text-lg font-semibold text-primary">
                    {customer.name[0].toUpperCase()}
                  </span>
                </div>
                <div className="flex gap-1 md:gap-2">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleViewLedger(customer);
                    }}
                    className="p-1.5 rounded hover:bg-primary-50 text-primary"
                    title="View Ledger"
                  >
                    <FileText className="h-4 w-4" />
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleEdit(customer);
                    }}
                    className="p-1.5 rounded hover:bg-slate-100 text-slate-600"
                  >
                    <Edit className="h-4 w-4" />
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDelete(customer.id);
                    }}
                    className="p-1.5 rounded hover:bg-red-50 text-red-600"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
              <h3 className="font-semibold text-sm md:text-base text-slate-900 mb-1 truncate">{customer.name}</h3>
              {customer.gstin && (
                <p className="text-xs md:text-sm text-slate-600 mb-1 md:mb-2 truncate">GSTIN: {customer.gstin}</p>
              )}
              {customer.phone && (
                <p className="text-xs md:text-sm text-slate-600 mb-1 md:mb-2">{customer.phone}</p>
              )}
              <div className="mt-3 md:mt-4 pt-3 md:pt-4 border-t border-slate-100">
                <p className="text-xs text-slate-500">Total Business</p>
                <p className="text-base md:text-lg font-bold font-manrope text-primary tabular-nums">
                  ₹{(customer.total_purchases || 0).toLocaleString('en-IN')}
                </p>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="text-center py-8 md:py-12 bg-white rounded-lg border border-slate-200">
          {searchQuery ? (
            <>
              <Search className="h-10 w-10 md:h-12 md:w-12 text-slate-300 mx-auto mb-3 md:mb-4" />
              <p className="text-sm md:text-base text-slate-600">No customers found matching &ldquo;{searchQuery}&rdquo;</p>
              <Button
                onClick={() => setSearchQuery('')}
                variant="outline"
                className="mt-3 md:mt-4 text-sm md:text-base"
              >
                Clear Search
              </Button>
            </>
          ) : (
            <>
              <Users className="h-10 w-10 md:h-12 md:w-12 text-slate-300 mx-auto mb-3 md:mb-4" />
              <p className="text-sm md:text-base text-slate-600">No customers yet</p>
              <Button
                onClick={() => setShowDialog(true)}
                className="mt-3 md:mt-4 bg-primary hover:bg-primary/90 text-sm md:text-base"
              >
                Add Your First Customer
              </Button>
            </>
          )}
        </div>
      )}

      {/* Dialog */}
      <Dialog open={showDialog} onOpenChange={setShowDialog}>
        <DialogContent data-testid="customer-dialog" className="max-w-[95vw] sm:max-w-md">
          <DialogHeader>
            <DialogTitle className="text-lg md:text-xl">{editMode ? 'Edit Customer' : 'Add Customer'}</DialogTitle>
          </DialogHeader>
          <div className="space-y-3 md:space-y-4 mt-4">
            <div>
              <Label htmlFor="name" className="text-xs md:text-sm">Name *</Label>
              <Input
                id="name"
                data-testid="customer-name"
                value={formData.name}
                onChange={(e) => setFormData({...formData, name: e.target.value})}
                placeholder="Enter customer name"
                className="text-sm h-9 md:h-10"
              />
            </div>
            <div>
              <Label htmlFor="gstin" className="text-xs md:text-sm">GSTIN</Label>
              <Input
                id="gstin"
                data-testid="customer-gstin"
                value={formData.gstin}
                onChange={(e) => setFormData({...formData, gstin: e.target.value})}
                placeholder="Enter GSTIN"
                className="text-sm h-9 md:h-10"
              />
            </div>
            <div>
              <Label htmlFor="email" className="text-xs md:text-sm">Email</Label>
              <Input
                id="email"
                data-testid="customer-email"
                type="email"
                value={formData.email}
                onChange={(e) => setFormData({...formData, email: e.target.value})}
                placeholder="Enter email"
                className="text-sm h-9 md:h-10"
              />
            </div>
            <div>
              <Label htmlFor="phone" className="text-xs md:text-sm">Phone</Label>
              <Input
                id="phone"
                data-testid="customer-phone"
                value={formData.phone}
                onChange={(e) => setFormData({...formData, phone: e.target.value})}
                placeholder="Enter phone number"
                className="text-sm h-9 md:h-10"
              />
            </div>
            <div>
              <Label htmlFor="address" className="text-xs md:text-sm">Address</Label>
              <Input
                id="address"
                data-testid="customer-address"
                value={formData.address}
                onChange={(e) => setFormData({...formData, address: e.target.value})}
                placeholder="Enter address"
                className="text-sm h-9 md:h-10"
              />
            </div>
            <div className="flex flex-col sm:flex-row gap-2 md:gap-3 justify-end pt-3 md:pt-4">
              <Button
                onClick={() => {
                  setShowDialog(false);
                  resetForm();
                }}
                variant="outline"
                className="w-full sm:w-auto text-sm md:text-base"
              >
                Cancel
              </Button>
              <Button
                data-testid="save-customer-btn"
                onClick={handleSubmit}
                className="bg-primary hover:bg-primary/90 w-full sm:w-auto text-sm md:text-base"
              >
                {editMode ? 'Update' : 'Add'} Customer
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default Customers;