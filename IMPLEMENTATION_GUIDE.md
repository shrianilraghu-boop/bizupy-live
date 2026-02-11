# BIZUPY Logo & Ledger Management System

## Application Overview
A complete business management system for handling company logos, financial ledger entries, and generating professional PDF reports.

## Features Implemented

### 1. Logo Management
- ✅ Upload company logos (PNG, JPG, JPEG, SVG)
- ✅ View all uploaded logos in a gallery
- ✅ Delete logos
- ✅ Set a default logo for PDF reports
- ✅ Logo preview and file management

### 2. Ledger System
- ✅ Create income and expense entries
- ✅ Edit existing entries
- ✅ Delete entries
- ✅ Filter by type (income/expense/all)
- ✅ Real-time financial summary (total income, expenses, balance)
- ✅ Date-based tracking
- ✅ Detailed descriptions for each entry

### 3. PDF Report Generation
- ✅ Generate professional PDF reports
- ✅ Include company logo in reports
- ✅ Financial summary (income, expenses, balance)
- ✅ Detailed ledger entries table
- ✅ Filter reports by date range
- ✅ Filter by entry type (income/expense)
- ✅ Download generated PDFs

### 4. Dashboard
- ✅ Financial overview with key metrics
- ✅ Recent transactions
- ✅ Logo summary
- ✅ Quick access to all features

## Tech Stack

### Backend
- **Framework**: FastAPI
- **Database**: MongoDB (with Motor async driver)
- **PDF Generation**: ReportLab
- **Image Processing**: Pillow (PIL)
- **File Upload**: Python multipart

### Frontend
- **Framework**: React 19
- **Routing**: React Router DOM v7
- **UI Components**: Radix UI (shadcn/ui)
- **Styling**: TailwindCSS
- **HTTP Client**: Axios
- **Notifications**: Sonner (toast)
- **Icons**: Lucide React

## API Endpoints

### Logo Management
- `POST /api/logos/upload` - Upload a logo
- `GET /api/logos` - List all logos
- `GET /api/logos/{logo_id}/file` - Get logo file
- `DELETE /api/logos/{logo_id}` - Delete a logo
- `PUT /api/logos/{logo_id}/default` - Set default logo

### Ledger Management
- `POST /api/ledger` - Create ledger entry
- `GET /api/ledger` - List entries (with optional filters)
- `GET /api/ledger/summary` - Get financial summary
- `PUT /api/ledger/{entry_id}` - Update entry
- `DELETE /api/ledger/{entry_id}` - Delete entry

### PDF Generation
- `POST /api/generate-pdf` - Generate PDF report
- `GET /api/download-pdf/{pdf_id}` - Download PDF

### System
- `GET /api/` - API welcome message
- `GET /api/health` - Health check

## Application Structure

```
/app
├── backend/
│   ├── server.py              # Main FastAPI application
│   ├── requirements.txt       # Python dependencies
│   ├── .env                   # Environment variables
│   ├── uploads/
│   │   └── logos/             # Uploaded logo files
│   └── generated_pdfs/        # Generated PDF reports
│
└── frontend/
    ├── src/
    │   ├── App.js             # Main React application
    │   ├── App.css            # Application styles
    │   ├── index.js           # Entry point
    │   ├── components/ui/     # UI components (50+ components)
    │   ├── hooks/             # React hooks
    │   └── lib/               # Utility functions
    ├── public/
    ├── package.json           # Node dependencies
    ├── tailwind.config.js     # Tailwind configuration
    └── .env                   # Frontend environment variables
```

## Environment Variables

### Backend (.env)
```
MONGO_URL=mongodb://localhost:27017
DB_NAME=test_database
CORS_ORIGINS=*
```

### Frontend (.env)
```
REACT_APP_BACKEND_URL=https://bizupy-ledger.preview.emergentagent.com
WDS_SOCKET_PORT=443
ENABLE_HEALTH_CHECK=false
```

## Services
All services managed by Supervisor:
- **Backend**: Port 8001 (FastAPI)
- **Frontend**: Port 3000 (React Dev Server)
- **MongoDB**: Port 27017
- **All services**: Running and healthy ✓

## Database Collections
- `logos` - Logo metadata and file information
- `ledger` - Financial ledger entries
- `pdfs` - Generated PDF metadata

## Usage

### Access the Application
- Frontend: https://bizupy-ledger.preview.emergentagent.com
- Backend API: https://bizupy-ledger.preview.emergentagent.com/api

### Managing Logos
1. Navigate to "Logos" page
2. Click "Upload Logo" and select a PNG, JPG, or JPEG file
3. Set a logo as default for PDF reports
4. Delete unwanted logos

### Managing Ledger Entries
1. Navigate to "Ledger" page
2. Click "Add Entry" to create a new entry
3. Fill in date, description, amount, and type
4. Edit or delete entries as needed
5. Filter by income/expense

### Generating PDF Reports
1. Navigate to "PDF Reports" page
2. Enter report title
3. Optional: Set date range filters
4. Optional: Filter by entry type
5. Click "Generate & Download PDF"
6. PDF will be generated and downloaded automatically

## Key Features
- ✅ Fully functional CRUD operations
- ✅ Real-time data updates
- ✅ Responsive design (mobile-friendly)
- ✅ Professional UI with modern components
- ✅ Error handling and user feedback
- ✅ File upload with validation
- ✅ PDF generation with company branding
- ✅ Financial calculations and summaries
- ✅ Filter and search capabilities

## Test Data
The application includes sample data:
- 3 ledger entries (2 income, 1 expense)
- 2 logos uploaded
- 1 PDF report generated
- Total Income: $3,500.50
- Total Expense: $250.00
- Balance: $3,250.50

## Notes
- SVG logos are supported for display but not in PDF generation (PDF only supports PNG, JPG, JPEG)
- All file uploads are stored in `/app/backend/uploads/logos/`
- Generated PDFs are stored in `/app/backend/generated_pdfs/`
- MongoDB uses UUID for all document IDs (not ObjectID)
- Hot reload is enabled for both frontend and backend during development

## Success Criteria
✅ All backend APIs working and tested
✅ All frontend pages implemented and functional
✅ Database connectivity established
✅ File upload and storage working
✅ PDF generation with logo integration
✅ Complete CRUD operations for ledger
✅ Responsive and modern UI
✅ All services running smoothly

The application is now fully operational and ready for use!
