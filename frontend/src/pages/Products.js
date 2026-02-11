import React, { useState, useEffect } from 'react';
import { api } from '../contexts/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/card';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from '../components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import {Package, AlertTriangle, TrendingUp, Search, Plus, Edit, Trash2, AlertCircle} from 'lucide-react';

const InventoryManager = () => {
  const [products, setProducts] = useState([]);
  const [dashboard, setDashboard] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [showDialog, setShowDialog] = useState(false);
  const [editingProduct, setEditingProduct] = useState(null);
  const [formData, setFormData] = useState({
    name: '',
    unit: 'pcs',
    default_price: '',
    available_quantity: '',
    reorder_level: ''
  });

  useEffect(() => {
    fetchProducts();
    fetchDashboard();
    fetchAlerts();
  }, []);

  const fetchProducts = async () => {
    try {
      const response = await api.get('/products');
      setProducts(response.data);
    } catch (error) {
      console.error('Error fetching products:', error);
      toast.error('Failed to load products');
    }
  };

  const fetchDashboard = async () => {
    try {
      const response = await api.get('/inventory/dashboard');
      setDashboard(response.data);
    } catch (error) {
      console.error('Error fetching dashboard:', error);
    }
  };

  const fetchAlerts = async () => {
    try {
      const response = await api.get('/inventory/alerts');
      setAlerts(response.data.alerts || []);
    } catch (error) {
      console.error('Error fetching alerts:', error);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const data = {
        ...formData,
        default_price: parseFloat(formData.default_price) || 0,
        available_quantity: parseFloat(formData.available_quantity) || 0,
        reorder_level: parseFloat(formData.reorder_level) || 0
      };

      if (editingProduct) {
        await api.put(`/products/${editingProduct.id}`, data);
        toast.success('Product updated successfully');
      } else {
        await api.post('/products', data);
        toast.success('Product added successfully');
      }

      setShowDialog(false);
      setEditingProduct(null);
      setFormData({
        name: '',
        unit: 'pcs',
        default_price: '',
        available_quantity: '',
        reorder_level: ''
      });
      fetchProducts();
      fetchDashboard();
      fetchAlerts();
    } catch (error) {
      console.error('Error saving product:', error);
      toast.error('Failed to save product');
    }
  };

  const handleEdit = (product) => {
    setEditingProduct(product);
    setFormData({
      name: product.name,
      unit: product.unit || 'pcs',
      default_price: product.default_price?.toString() || '',
      available_quantity: product.available_quantity?.toString() || '',
      reorder_level: product.reorder_level?.toString() || ''
    });
    setShowDialog(true);
  };

  const handleDelete = async (productId) => {
    if (!window.confirm('Delete this product?')) return;
    try {
      await api.delete(`/products/${productId}`);
      toast.success('Product deleted successfully');
      fetchProducts();
      fetchDashboard();
    } catch (error) {
      console.error('Error deleting product:', error);
      toast.error('Failed to delete product');
    }
  };

  const filteredProducts = products.filter(p =>
    p.name.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const getStockBadge = (product) => {
    const available = product.available_quantity || 0;
    const reorder = product.reorder_level || 0;
    
    if (reorder === 0) return null;
    
    if (available <= reorder * 0.1) {
      return <span className="px-2 py-1 text-xs font-semibold rounded-full bg-red-100 text-red-700">Critical</span>;
    } else if (available <= reorder * 0.3) {
      return <span className="px-2 py-1 text-xs font-semibold rounded-full bg-yellow-100 text-yellow-700">Low</span>;
    }
    return <span className="px-2 py-1 text-xs font-semibold rounded-full bg-green-100 text-green-700">Healthy</span>;
  };

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Inventory Manager</h1>
          <p className="text-gray-600 mt-1">Manage your product inventory and stock levels</p>
        </div>
        <Dialog open={showDialog} onOpenChange={setShowDialog}>
          <DialogTrigger asChild>
            <Button onClick={() => {
              setEditingProduct(null);
              setFormData({
                name: '',
                unit: 'pcs',
                default_price: '',
                available_quantity: '',
                reorder_level: ''
              });
            }}>
              <Plus className="h-4 w-4 mr-2" />
              Add Product
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>{editingProduct ? 'Edit Product' : 'Add New Product'}</DialogTitle>
              <DialogDescription>
                {editingProduct ? 'Update product details' : 'Add a new product to your inventory'}
              </DialogDescription>
            </DialogHeader>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <Label htmlFor="name">Product Name *</Label>
                <Input
                  id="name"
                  value={formData.name}
                  onChange={(e) => setFormData({...formData, name: e.target.value})}
                  required
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="unit">Unit</Label>
                  <Select value={formData.unit} onValueChange={(value) => setFormData({...formData, unit: value})}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="pcs">Pieces</SelectItem>
                      <SelectItem value="kg">Kilogram</SelectItem>
                      <SelectItem value="ltr">Liter</SelectItem>
                      <SelectItem value="box">Box</SelectItem>
                      <SelectItem value="ton">Ton</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label htmlFor="default_price">Default Price (₹)</Label>
                  <Input
                    id="default_price"
                    type="number"
                    step="0.01"
                    value={formData.default_price}
                    onChange={(e) => setFormData({...formData, default_price: e.target.value})}
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="available_quantity">Available Quantity *</Label>
                  <Input
                    id="available_quantity"
                    type="number"
                    step="0.01"
                    value={formData.available_quantity}
                    onChange={(e) => setFormData({...formData, available_quantity: e.target.value})}
                    required
                  />
                  <p className="text-xs text-gray-500 mt-1">Current stock in inventory</p>
                </div>
                <div>
                  <Label htmlFor="reorder_level">Reorder Level</Label>
                  <Input
                    id="reorder_level"
                    type="number"
                    step="0.01"
                    value={formData.reorder_level}
                    onChange={(e) => setFormData({...formData, reorder_level: e.target.value})}
                  />
                  <p className="text-xs text-gray-500 mt-1">Alert when below 10% of this</p>
                </div>
              </div>
              <DialogFooter>
                <Button type="submit">{editingProduct ? 'Update Product' : 'Add Product'}</Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {/* Low Stock Alerts */}
      {alerts.length > 0 && (
        <Card className="border-red-200 bg-red-50">
          <CardHeader>
            <CardTitle className="flex items-center text-red-700">
              <AlertCircle className="h-5 w-5 mr-2" />
              Low Stock Alerts ({alerts.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {alerts.slice(0, 3).map((alert) => (
                <div key={alert.product_id} className="flex items-center justify-between p-3 bg-white rounded-lg border border-red-200">
                  <div>
                    <p className="font-medium text-gray-900">{alert.product_name}</p>
                    <p className="text-sm text-red-600">Only {alert.available_quantity} {alert.unit} left in stock!</p>
                  </div>
                  <Button size="sm" variant="outline" onClick={() => {
                    const product = products.find(p => p.id === alert.product_id);
                    if (product) handleEdit(product);
                  }}>
                    <Edit className="h-4 w-4 mr-1" />
                    Restock
                  </Button>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Dashboard Cards */}
      {dashboard && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Critical Products */}
          <Card className="border-red-300">
            <CardHeader className="pb-3">
              <CardTitle className="text-lg flex items-center text-red-700">
                <AlertTriangle className="h-5 w-5 mr-2" />
                Critical Stock
              </CardTitle>
              <CardDescription>Products below 10% stock</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-red-700">{dashboard.critical_count}</div>
              {dashboard.critical_products.length > 0 && (
                <div className="mt-4 space-y-2">
                  {dashboard.critical_products.slice(0, 3).map((product) => (
                    <div key={product.id} className="flex justify-between text-sm">
                      <span className="text-gray-700">{product.name}</span>
                      <span className="font-semibold text-red-600">
                        {product.available_quantity} {product.unit}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Most Ordered Products */}
          <Card className="border-green-300">
            <CardHeader className="pb-3">
              <CardTitle className="text-lg flex items-center text-green-700">
                <TrendingUp className="h-5 w-5 mr-2" />
                Most Ordered
              </CardTitle>
              <CardDescription>Top selling products</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-green-700">
                {dashboard.most_ordered_products.length}
              </div>
              {dashboard.most_ordered_products.length > 0 && (
                <div className="mt-4 space-y-2">
                  {dashboard.most_ordered_products.slice(0, 3).map((product) => (
                    <div key={product.id} className="flex justify-between text-sm">
                      <span className="text-gray-700">{product.name}</span>
                      <span className="font-semibold text-green-600">
                        {product.total_ordered} sold
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Total Products */}
          <Card className="border-blue-300">
            <CardHeader className="pb-3">
              <CardTitle className="text-lg flex items-center text-blue-700">
                <Package className="h-5 w-5 mr-2" />
                Total Products
              </CardTitle>
              <CardDescription>Items in inventory</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-blue-700">{dashboard.total_products}</div>
              <div className="mt-4 space-y-1 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-600">Healthy:</span>
                  <span className="font-semibold text-green-600">
                    {dashboard.total_products - dashboard.critical_count - dashboard.low_stock_count}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Low:</span>
                  <span className="font-semibold text-yellow-600">{dashboard.low_stock_count}</span>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Search and Products List */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>All Products</CardTitle>
            <div className="relative w-64">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              <Input
                type="text"
                placeholder="Search products..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10"
              />
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b">
                  <th className="text-left py-3 px-4 font-semibold text-gray-700">Product Name</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-700">Available Qty</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-700">Reorder Level</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-700">Total Ordered</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-700">Price</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-700">Status</th>
                  <th className="text-right py-3 px-4 font-semibold text-gray-700">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredProducts.length === 0 ? (
                  <tr>
                    <td colSpan="7" className="text-center py-8 text-gray-500">
                      {searchTerm ? 'No products found' : 'No products yet. Add your first product!'}
                    </td>
                  </tr>
                ) : (
                  filteredProducts.map((product) => (
                    <tr key={product.id} className="border-b hover:bg-gray-50">
                      <td className="py-3 px-4">
                        <div className="font-medium text-gray-900">{product.name}</div>
                        <div className="text-sm text-gray-500">{product.unit}</div>
                      </td>
                      <td className="py-3 px-4">
                        <span className="font-semibold">
                          {product.available_quantity || 0}
                        </span>
                      </td>
                      <td className="py-3 px-4">{product.reorder_level || 0}</td>
                      <td className="py-3 px-4">{product.total_ordered || 0}</td>
                      <td className="py-3 px-4">₹{product.default_price?.toFixed(2) || '0.00'}</td>
                      <td className="py-3 px-4">{getStockBadge(product)}</td>
                      <td className="py-3 px-4">
                        <div className="flex justify-end gap-2">
                          <Button size="sm" variant="ghost" onClick={() => handleEdit(product)}>
                            <Edit className="h-4 w-4" />
                          </Button>
                          <Button size="sm" variant="ghost" onClick={() => handleDelete(product.id)}>
                            <Trash2 className="h-4 w-4 text-red-600" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default InventoryManager;
