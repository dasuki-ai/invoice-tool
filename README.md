# Invoice Tool

A full-stack invoice creation webapp with React frontend and FastAPI backend.

## Features

- **Backend-only account creation** - Users can only be created via CLI script
- **Company management** - Save companies with contact details and default notes
- **Invoice presets** - Create templates for common invoice items (e.g., "5 hours @ €20/h")
- **Monthly invoice building** - Add items throughout the month, finalize when ready
- **PDF generation** - Download professional PDF invoices
- **Dashboard with previews** - Quick overview of all invoices with instant previews

## Tech Stack

- **Frontend**: React 18, Vite, TailwindCSS, React Router
- **Backend**: Python FastAPI, SQLAlchemy, SQLite
- **PDF Generation**: WeasyPrint
- **Authentication**: JWT tokens with bcrypt password hashing

## Setup

### Prerequisites

- Python 3.10+
- Node.js 18+
- WeasyPrint dependencies (see [WeasyPrint docs](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#installation))

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create a user
python create_user.py create admin yourpassword

# Run the server
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

The frontend will be available at http://localhost:5173

## Docker Deployment

You can run the full stack with Docker Compose (recommended for VPS/GCP VM).

### Prerequisites

- Docker Engine + Docker Compose plugin

### Run

From the project root:

```bash
export SECRET_KEY="replace-with-a-long-random-secret"
docker compose up -d --build
```

App URL:

- `http://<your-server-ip>/`

### Create admin/user account inside container

```bash
docker compose exec backend python create_user.py create <username> <password>
```

### Stop

```bash
docker compose down
```

### Data persistence

- SQLite DB is stored in Docker volume `invoice_tool_data`.
- Backups: `docker run --rm -v invoice_tool_data:/data -v $PWD:/backup alpine cp /data/invoice_tool.db /backup/`

## User Management

Users can only be created from the command line:

```bash
cd backend

# Create a new user
python create_user.py create <username> <password>

# List all users
python create_user.py list

# Delete a user
python create_user.py delete <username>
```

## Project Structure

```
invoice-tool/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entry
│   │   ├── config.py            # Settings
│   │   ├── database.py          # SQLAlchemy setup
│   │   ├── models.py            # Database models
│   │   ├── schemas.py           # Pydantic schemas
│   │   ├── auth.py              # JWT authentication
│   │   ├── routers/
│   │   │   ├── auth.py          # Login endpoints
│   │   │   ├── companies.py     # Company & preset CRUD
│   │   │   └── invoices.py      # Invoice management
│   │   └── services/
│   │       └── pdf_generator.py # PDF creation
│   ├── create_user.py           # CLI for user management
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/client.js        # API client
│   │   ├── context/AuthContext.jsx
│   │   ├── components/
│   │   │   ├── Layout.jsx
│   │   │   ├── InvoicePreview.jsx
│   │   │   ├── NewInvoiceModal.jsx
│   │   │   ├── CompanyModal.jsx
│   │   │   └── PresetModal.jsx
│   │   ├── pages/
│   │   │   ├── Login.jsx
│   │   │   ├── DashboardPage.jsx
│   │   │   ├── CompaniesPage.jsx
│   │   │   ├── CompanyDetailPage.jsx
│   │   │   └── InvoicePage.jsx
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
└── README.md
```

## API Endpoints

### Authentication
- `POST /api/auth/login` - Login with username/password
- `GET /api/auth/me` - Get current user info

### Companies
- `GET /api/companies/` - List all companies
- `POST /api/companies/` - Create a company
- `GET /api/companies/{id}` - Get company details
- `PUT /api/companies/{id}` - Update a company
- `DELETE /api/companies/{id}` - Delete a company

### Presets
- `GET /api/companies/{id}/presets` - List presets
- `POST /api/companies/{id}/presets` - Create a preset
- `PUT /api/companies/{id}/presets/{preset_id}` - Update a preset
- `DELETE /api/companies/{id}/presets/{preset_id}` - Delete a preset

### Invoices
- `GET /api/invoices/` - List all invoices (with filters)
- `POST /api/invoices/` - Create an invoice
- `GET /api/invoices/{id}` - Get invoice details
- `PUT /api/invoices/{id}` - Update an invoice
- `DELETE /api/invoices/{id}` - Delete an invoice
- `POST /api/invoices/{id}/finalize` - Finalize an invoice
- `GET /api/invoices/{id}/pdf` - Download PDF

### Invoice Items
- `POST /api/invoices/{id}/items` - Add an item
- `POST /api/invoices/{id}/items/bulk` - Add multiple items
- `PUT /api/invoices/{id}/items/{item_id}` - Update an item
- `DELETE /api/invoices/{id}/items/{item_id}` - Delete an item

## Environment Variables

Create a `.env` file in the backend directory:

```env
SECRET_KEY=your-super-secret-key-change-this
DATABASE_URL=sqlite:///./invoice_tool.db
```

## License

MIT
