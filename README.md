<<<<<<< HEAD
# National-Health-Portal-
The Universal Health ID Portal is envisioned as a one-stop, government-linked platform designed to consolidate every aspect of an individual's healthcare journey
=======
# Health Portal Project (API-Only Version)

A healthcare management system API with user authentication and role-based access control.

> **Note:** This project has been converted to an API-only version, removing all frontend components. For API documentation, see [README_API_ONLY.md](README_API_ONLY.md).

## Setup Instructions

1. Create and activate a Python virtual environment:
```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Database Setup:
   - Install MySQL if not already installed
   - Create a new MySQL database for the project
   - Update database settings in `health_portal/settings.py`

4. Environment Variables:
   Create a `.env` file in the root directory with:
```
DEBUG=True
SECRET_KEY=your-secret-key
DB_NAME=your_db_name
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=localhost
DB_PORT=3306
```

5. Run Migrations:
```bash
python manage.py migrate
```

6. Start the Development Server:
```bash
python manage.py runserver
```

The server will start at http://127.0.0.1:8000/

## API Endpoints

### Authentication
- POST `/api/auth/register/` - Register a new user
- POST `/api/auth/login/` - Login user
- POST `/api/auth/logout/` - Logout user

### User Management
- GET `/api/user/profile/<user_id>/` - Get user profile

## User Roles
- Patient
- Doctor
- Hospital
- Insurance Provider

Each role has specific fields and permissions within the system.
