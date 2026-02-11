import React, { useState, useEffect, useRef } from 'react';
import { Search, Check } from 'lucide-react';
import { Input } from './ui/input';
import { api } from '../contexts/AuthContext';

const ProductSelector = ({ value, onChange, onSelect }) => {
  const [products, setProducts] = useState([]);
  const [filteredProducts, setFilteredProducts] = useState([]);
  const [searchQuery, setSearchQuery] = useState(value || '');
  const [showDropdown, setShowDropdown] = useState(false);
  const [selectedProduct, setSelectedProduct] = useState(null);
  const wrapperRef = useRef(null);

  useEffect(() => {
    fetchProducts();
  }, []);

  useEffect(() => {
    // Handle clicks outside dropdown
    const handleClickOutside = (event) => {
      if (wrapperRef.current && !wrapperRef.current.contains(event.target)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  useEffect(() => {
    // Filter products based on search query
    if (searchQuery.trim() === '') {
      setFilteredProducts(products);
    } else {
      const filtered = products.filter(product =>
        product.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        (product.hsn_code && product.hsn_code.includes(searchQuery))
      );
      setFilteredProducts(filtered);
    }
  }, [searchQuery, products]);

  const fetchProducts = async () => {
    try {
      const response = await api.get('/products');
      setProducts(response.data);
      setFilteredProducts(response.data);
    } catch (error) {
      console.error('Error fetching products:', error);
    }
  };

  const handleInputChange = (e) => {
    const value = e.target.value;
    setSearchQuery(value);
    onChange && onChange(value);
    setShowDropdown(true);
  };

  const handleSelectProduct = (product) => {
    setSearchQuery(product.name);
    setSelectedProduct(product);
    setShowDropdown(false);
    
    // Call onSelect with product details
    onSelect && onSelect({
      product_name: product.name,
      hsn_code: product.hsn_code || '',
      rate: product.price || 0,
      unit: product.unit || 'pcs'
    });
  };

  return (
    <div ref={wrapperRef} className="relative w-full">
      <div className="relative">
        <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-slate-400" />
        <Input
          type="text"
          value={searchQuery}
          onChange={handleInputChange}
          onFocus={() => setShowDropdown(true)}
          placeholder="Search products..."
          className="pl-10"
        />
      </div>
      
      {showDropdown && filteredProducts.length > 0 && (
        <div className="absolute z-50 w-full mt-1 bg-white border border-slate-200 rounded-md shadow-lg max-h-60 overflow-auto">
          {filteredProducts.map((product) => (
            <div
              key={product.id}
              onClick={() => handleSelectProduct(product)}
              className="px-4 py-2 hover:bg-slate-50 cursor-pointer flex items-center justify-between"
            >
              <div>
                <div className="font-medium text-slate-900">{product.name}</div>
                <div className="text-sm text-slate-500">
                  {product.hsn_code && `HSN: ${product.hsn_code}`}
                  {product.price && ` • ₹${product.price}`}
                </div>
              </div>
              {selectedProduct?.id === product.id && (
                <Check className="h-4 w-4 text-primary" />
              )}
            </div>
          ))}
        </div>
      )}
      
      {showDropdown && filteredProducts.length === 0 && searchQuery && (
        <div className="absolute z-50 w-full mt-1 bg-white border border-slate-200 rounded-md shadow-lg p-4 text-center text-slate-500">
          No products found. Add products in the Products tab.
        </div>
      )}
    </div>
  );
};

export default ProductSelector;
