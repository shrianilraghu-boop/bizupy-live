import React, { useState, useEffect, useRef } from 'react';
import { Send, Upload, Bot, Trash2, Loader, CheckCircle, AlertCircle, Image as ImageIcon } from 'lucide-react';
import { Button } from '../components/ui/button';
import { api } from '../contexts/AuthContext';
import { toast } from 'sonner';
import UpgradeModal from '../components/UpgradeModal';

const BizBot = () => {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [showUpgradeModal, setShowUpgradeModal] = useState(false);
  const [accessDenied, setAccessDenied] = useState(false);
  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    loadChatHistory();
  }, []);

  const loadChatHistory = async () => {
    try {
      const response = await api.get('/bizbot/history?limit=50');
      const chats = response.data.chats || [];
      
      // Convert to message format
      const formattedMessages = [];
      chats.reverse().forEach(chat => {
        formattedMessages.push({
          role: 'user',
          content: chat.message,
          hasImages: chat.has_images,
          imageCount: chat.image_count,
          timestamp: chat.timestamp
        });
        formattedMessages.push({
          role: 'assistant',
          content: chat.response,
          actions: chat.actions_taken,
          timestamp: chat.timestamp
        });
      });
      
      setMessages(formattedMessages);
    } catch (error) {
      // Check if access denied (403)
      if (error.response?.status === 403) {
        setAccessDenied(true);
        setShowUpgradeModal(true);
      }
      console.error('Failed to load chat history:', error);
    } finally {
      setLoadingHistory(false);
    }
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();
    
    if (!inputMessage.trim() && selectedFiles.length === 0) {
      return;
    }

    const userMessage = {
      role: 'user',
      content: inputMessage,
      hasImages: selectedFiles.length > 0,
      imageCount: selectedFiles.length,
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setLoading(true);

    try {
      const formData = new FormData();
      formData.append('message', inputMessage);
      
      selectedFiles.forEach(file => {
        formData.append('files', file);
      });

      const response = await api.post('/bizbot/chat', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      const assistantMessage = {
        role: 'assistant',
        content: response.data.response,
        actions: response.data.actions_taken,
        timestamp: new Date().toISOString()
      };

      setMessages(prev => [...prev, assistantMessage]);
      setSelectedFiles([]);
      
      if (response.data.success) {
        toast.success('Task completed successfully!');
      }
    } catch (error) {
      // Handle access denied (403)
      if (error.response?.status === 403) {
        const errorDetail = error.response?.data?.detail;
        
        if (typeof errorDetail === 'object' && errorDetail !== null) {
          const message = errorDetail.message || 'BizBot access requires Business plan';
          toast.error(message, { duration: 5000 });
          
          if (errorDetail.upgrade_required) {
            setAccessDenied(true);
            setShowUpgradeModal(true);
          }
        } else {
          toast.error('BizBot access requires Business plan');
          setAccessDenied(true);
          setShowUpgradeModal(true);
        }
        
        const errorMessage = {
          role: 'assistant',
          content: '🔒 BizBot AI Assistant is available only for Business plan users. Please upgrade to access this feature.',
          timestamp: new Date().toISOString()
        };
        setMessages(prev => [...prev, errorMessage]);
      } else {
        toast.error('Failed to send message');
        const errorMessage = {
          role: 'assistant',
          content: '❌ Sorry, I encountered an error processing your request. Please try again.',
          timestamp: new Date().toISOString()
        };
        setMessages(prev => [...prev, errorMessage]);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleFileSelect = (e) => {
    const files = Array.from(e.target.files);
    setSelectedFiles(prev => [...prev, ...files]);
  };

  const removeFile = (index) => {
    setSelectedFiles(prev => prev.filter((_, i) => i !== index));
  };

  const clearHistory = async () => {
    if (!window.confirm('Are you sure you want to clear all chat history?')) {
      return;
    }

    try {
      await api.delete('/bizbot/history');
      setMessages([]);
      toast.success('Chat history cleared');
    } catch (error) {
      toast.error('Failed to clear history');
    }
  };

  const renderMessage = (message, index) => {
    const isUser = message.role === 'user';
    
    return (
      <div
        key={index}
        className={`flex gap-3 md:gap-4 ${isUser ? 'justify-end' : 'justify-start'} mb-3 md:mb-4`}
      >
        {!isUser && (
          <div className="h-8 w-8 md:h-10 md:w-10 rounded-full bg-primary-100 flex items-center justify-center flex-shrink-0">
            <Bot className="h-4 w-4 md:h-5 md:w-5 text-primary" />
          </div>
        )}
        
        <div className={`max-w-[85%] md:max-w-[70%] ${isUser ? 'order-first' : ''}`}>
          <div
            className={`rounded-lg p-3 md:p-4 ${
              isUser
                ? 'bg-primary text-white'
                : 'bg-white border border-slate-200'
            }`}
          >
            {message.hasImages && (
              <div className="flex items-center gap-2 text-xs md:text-sm mb-2 opacity-75">
                <ImageIcon className="h-3 w-3 md:h-4 md:w-4" />
                <span>{message.imageCount} image(s) attached</span>
              </div>
            )}
            
            <div className="text-sm md:text-base whitespace-pre-wrap">{message.content}</div>
            
            {message.actions && message.actions.length > 0 && (
              <div className="mt-3 pt-3 border-t border-slate-200">
                <p className="text-xs font-semibold text-slate-500 uppercase mb-2">Actions Completed:</p>
                {message.actions.map((action, idx) => (
                  <div key={idx} className="flex items-start gap-2 text-xs md:text-sm text-slate-700 mb-1">
                    <CheckCircle className="h-3 w-3 md:h-4 md:w-4 text-green-600 flex-shrink-0 mt-0.5" />
                    <span>{JSON.stringify(action, null, 2)}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
          
          <p className="text-xs text-slate-400 mt-1 px-2">
            {new Date(message.timestamp).toLocaleTimeString()}
          </p>
        </div>
        
        {isUser && (
          <div className="h-8 w-8 md:h-10 md:w-10 rounded-full bg-slate-200 flex items-center justify-center flex-shrink-0">
            <span className="text-sm md:text-base font-semibold text-slate-700">U</span>
          </div>
        )}
      </div>
    );
  };

  if (loadingHistory) {
    return (
      <div className="flex items-center justify-center h-96">
        <Loader className="h-8 w-8 text-primary animate-spin" />
      </div>
    );
  }

  return (
    <div className="h-[calc(100vh-8rem)] flex flex-col bg-slate-50">
      {/* Upgrade Modal */}
      <UpgradeModal
        isOpen={showUpgradeModal}
        onClose={() => setShowUpgradeModal(false)}
        feature="bizbot_access"
        currentPlan={0}
      />

      {/* Header */}
      <div className="bg-white border-b border-slate-200 p-3 md:p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 md:gap-3">
            <div className="h-10 w-10 md:h-12 md:w-12 rounded-full bg-primary-100 flex items-center justify-center">
              <Bot className="h-5 w-5 md:h-6 md:w-6 text-primary" />
            </div>
            <div>
              <h1 className="text-lg md:text-xl font-bold font-manrope text-slate-900">BizBot AI Assistant</h1>
              <p className="text-xs md:text-sm text-slate-600">Your intelligent business automation assistant</p>
            </div>
          </div>
          
          <Button
            variant="ghost"
            size="sm"
            onClick={clearHistory}
            className="text-xs md:text-sm"
            title="Clear chat history"
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-3 md:p-4 space-y-3 md:space-y-4">
        {messages.length === 0 && (
          <div className="text-center py-8 md:py-12">
            <Bot className="h-12 w-12 md:h-16 md:w-16 text-slate-300 mx-auto mb-3 md:mb-4" />
            <h2 className="text-lg md:text-xl font-semibold text-slate-900 mb-2">Welcome to BizBot!</h2>
            <p className="text-sm md:text-base text-slate-600 max-w-md mx-auto mb-4 md:mb-6">
              I can help you automate OMC cycles, analyze business data, manage inventory, and much more!
            </p>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2 md:gap-3 max-w-2xl mx-auto text-left">
              <div className="bg-white rounded-lg border border-slate-200 p-3 md:p-4">
                <p className="text-xs md:text-sm font-medium text-slate-900 mb-1">📄 Automate OMC</p>
                <p className="text-xs text-slate-600">"I have attached all images, complete the OMC cycle"</p>
              </div>
              
              <div className="bg-white rounded-lg border border-slate-200 p-3 md:p-4">
                <p className="text-xs md:text-sm font-medium text-slate-900 mb-1">📊 Business Insights</p>
                <p className="text-xs text-slate-600">"Who are the top 3 billing customers this week?"</p>
              </div>
              
              <div className="bg-white rounded-lg border border-slate-200 p-3 md:p-4">
                <p className="text-xs md:text-sm font-medium text-slate-900 mb-1">📦 Manage Inventory</p>
                <p className="text-xs text-slate-600">"Add a new product: Widget A, HSN 8481, ₹150"</p>
              </div>
              
              <div className="bg-white rounded-lg border border-slate-200 p-3 md:p-4">
                <p className="text-xs md:text-sm font-medium text-slate-900 mb-1">💰 Sales Reports</p>
                <p className="text-xs text-slate-600">"Show me this month's sales summary"</p>
              </div>
            </div>
          </div>
        )}
        
        {messages.map((message, index) => renderMessage(message, index))}
        
        {loading && (
          <div className="flex gap-3 md:gap-4 justify-start mb-3 md:mb-4">
            <div className="h-8 w-8 md:h-10 md:w-10 rounded-full bg-primary-100 flex items-center justify-center">
              <Bot className="h-4 w-4 md:h-5 md:w-5 text-primary" />
            </div>
            <div className="bg-white border border-slate-200 rounded-lg p-3 md:p-4">
              <Loader className="h-4 w-4 md:h-5 md:w-5 text-primary animate-spin" />
            </div>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="bg-white border-t border-slate-200 p-3 md:p-4">
        {selectedFiles.length > 0 && (
          <div className="mb-2 md:mb-3 flex flex-wrap gap-2">
            {selectedFiles.map((file, index) => (
              <div
                key={index}
                className="flex items-center gap-2 bg-slate-100 rounded px-2 md:px-3 py-1 md:py-1.5 text-xs md:text-sm"
              >
                <ImageIcon className="h-3 w-3 md:h-4 md:w-4" />
                <span className="truncate max-w-[150px] md:max-w-[200px]">{file.name}</span>
                <button onClick={() => removeFile(index)} className="text-slate-500 hover:text-red-600">
                  ×
                </button>
              </div>
            ))}
          </div>
        )}
        
        <form onSubmit={handleSendMessage} className="flex gap-2">
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileSelect}
            accept="image/*,.pdf"
            multiple
            className="hidden"
          />
          
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => fileInputRef.current?.click()}
            className="flex-shrink-0"
          >
            <Upload className="h-4 w-4" />
          </Button>
          
          <input
            type="text"
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            placeholder="Ask me anything or upload documents..."
            className="flex-1 px-3 md:px-4 py-2 text-sm md:text-base border border-slate-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary"
            disabled={loading}
          />
          
          <Button
            type="submit"
            disabled={loading || (!inputMessage.trim() && selectedFiles.length === 0)}
            className="bg-primary hover:bg-primary/90 flex-shrink-0"
          >
            <Send className="h-4 w-4" />
          </Button>
        </form>
        
        <p className="text-xs text-slate-500 mt-2 text-center">
          BizBot can make mistakes. Verify important information.
        </p>
      </div>
    </div>
  );
};

export default BizBot;
