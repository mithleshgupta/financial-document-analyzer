# Financial Document Analyzer - Interviewer Setup & Demo Guide

##  **PROJECT OVERVIEW**

This is a **production-grade, full-stack AI-powered financial document analysis system** built with:
- **Backend**: FastAPI + PostgreSQL + JWT Authentication + CrewAI
- **Frontend**: React with modern UI patterns
- **AI Integration**: Custom prompt support with CrewAI agents
- **Security**: Rate limiting, input validation, file security, role-based access
- **Scalability**: Redis caching, background jobs, async patterns

---

## **QUICK SETUP (5 minutes)**

### **Prerequisites**
- Python 3.11+
- Node.js 18+
- PostgreSQL running (or update DATABASE_URL in .env)

### **Setup Steps**
```bash
# 1. Clone and enter directory
git clone <repo-url>
cd financial-document-analyzer

# 2. Create environment file
cp .env.example .env
# Edit .env with your DATABASE_URL and OPENAI_API_KEY

# 3. Install dependencies
pip install -r requirements.txt
cd frontend && npm install && cd ..

# 4. Start backend (Terminal 1)
python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload

# 5. Start frontend (Terminal 2)
cd frontend && npm start
```

### **Access the Application**
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8001
- **API Docs**: http://localhost:8001/docs

---

## **ADMIN FLOW & PASSWORD POLICY**

### **First Admin (Super Admin) Setup**
1. **First-Time Access:**
   - On a fresh system, the first person to register becomes the "Super Admin" (main admin).
   - This is a one-time setup. No other users can register without admin approval after this.
2. **Super Admin Powers:**
   - Can create new users (admins or viewers)
   - Can view and manage all users
   - Has full access to all system features, including the Administration tab

### **Creating Additional Admins and Users**
1. **Login as Super Admin**
2. **Go to Administration Tab → Add New User**
3. **Fill out the form:**
   - Choose role: `admin` (full access) or `viewer` (limited access)
   - Set username, email, full name, and password
4. **Share credentials** with the new user (admin or viewer)

### **Admin Permissions**
- **All admins** (including those created by the super admin) can:
  - Create new users (admins or viewers)
  - Manage existing users
  - Access all admin features
- **Viewers** can only use analysis features and view their own results; they cannot manage users.

**Note:** In a real enterprise system, you may want to restrict admin creation to only the super admin for tighter security. For this project, all admins have equal permissions for simplicity.

### **Password Policy**
- **Minimum Length:** 8 characters
- **Recommended:** Use a mix of uppercase, lowercase, numbers, and symbols
- **Default/Temporary Passwords:**
  - When creating a new user, set a strong temporary password (e.g., `TempPass123!`)
  - Instruct users to change their password after first login (if you implement password change)
- **Storage:** All passwords are securely hashed with bcrypt and never stored in plain text

**Example Strong Passwords:**
```
TempPass123!
Secure2025#
Viewer@789
```

**Security Tip:** Never share passwords over insecure channels. Always use strong, unique passwords for each user.

---

## **USER ROLES & AUTHENTICATION FLOW**

### **First Admin Setup (Required)**
1. **Initial Access**: When you first visit the app, you'll see a "First Time Setup" screen
2. **Create Super Admin**: Fill out the form to create the first administrator account
3. **Auto-Login**: System automatically logs you in after admin creation
4. **Bootstrap Security**: This is a one-time setup; subsequent users must be created by admins

### **Admin Role Capabilities**
- **User Management**: Create new users (admin or viewer roles)
- **System Administration**: View all users, audit logs, system statistics
- **Cache Management**: View cache status, clear cache if Redis is available
- **Full Access**: All document and analysis features

### **Viewer Role Capabilities**
- **Document Upload**: Upload and analyze financial PDFs
- **Analysis History**: View their own analysis results and documents
- **Export Functions**: Download results in JSON, TXT, or CSV formats
- **Limited Access**: Cannot create users or access admin functions

### **Authentication Security**
- **JWT Tokens**: Secure, stateless authentication with automatic expiration (30 minutes)
- **Password Security**: Bcrypt hashing with salt
- **Role-Based Access**: Endpoints are protected based on user roles
- **Session Management**: Tokens stored securely in localStorage

---

##  **CORE FEATURES DEMONSTRATION**

### **1. Document Analysis (The Main Feature)**
**Location**: Dashboard → Analysis Tab

**Custom Prompt Support** (Key Innovation):
```
# Agent: Senior Investment Analyst
## Task: Focus on revenue growth trends and provide investment recommendations with risk assessment. Include competitor analysis if mentioned.
```

**Two Analysis Options**:
- **Sample Document**: Test with built-in Tesla Q2 2025 financial report
- **File Upload**: Drag & drop or select any PDF file (up to 100MB)

**Process Flow**:
1. User enters custom prompt or uses default
2. System validates file (PDF only, size limits, security checks)
3. Text extraction from PDF using PyPDF2
4. CrewAI agent analyzes using the EXACT custom prompt provided
5. Results displayed with full analysis, metadata, and export options

### **2. Analysis Results & History**
**Location**: Dashboard → Results Tab, History Tab

**Features**:
- **Full Analysis Display**: Complete AI-generated insights based on custom prompts
- **Metadata Tracking**: Processing time, document info, query used
- **Export Options**: JSON, TXT, CSV formats with proper formatting
- **History Management**: Search, filter, and view all previous analyses
- **Detailed View**: Click any historical analysis to view full results

### **3. Admin Panel**
**Location**: Dashboard → Administration Tab (Admin only)

**User Management**:
- **View All Users**: Complete user list with roles and join dates
- **Create New Users**: Add admin or viewer accounts
- **Role Assignment**: Assign appropriate permissions

**System Monitoring**:
- **Statistics Dashboard**: User count, document count, analysis count
- **Cache Status**: Redis availability and performance metrics
- **System Health**: Database connection, service availability

---

##  **EDGE CASES IMPLEMENTED**

### **Document Processing Edge Cases**
 **Corrupted/Password-Protected PDFs**: Graceful error handling with user-friendly messages  
 **Large Documents (>100MB)**: File size validation with configurable limits  
 **Non-English Documents**: Processed successfully (analysis quality depends on LLM)  
 **Poor OCR Quality**: Fallback handling when text extraction fails  
 **Complex Tables/Charts**: Best-effort text extraction with error handling  

### **API & System Edge Cases**
 **Concurrent Uploads**: Multi-user support with proper isolation  
 **Network Timeouts**: Background job support and timeout handling  
 **Memory Exhaustion**: File size limits and chunked processing  
 **Database Failures**: Exception handling with graceful degradation  
 **Rate Limiting**: 100 requests/minute with proper error responses  
 **Invalid Files**: File type validation (PDF only) with security checks  
 **Long Prompts**: Input validation and length limits  

---

## **SYSTEM ARCHITECTURE**

### **Backend Structure**
```
app/
├── api/           # REST API endpoints (auth, documents, analysis, admin)
├── core/          # Authentication, security, configuration
├── models/        # SQLAlchemy database models
├── schemas/       # Pydantic data validation
├── services/      # Business logic (AI agents, caching, background jobs)
└── db/            # Database connection and session management
```

### **Key Technical Decisions**
- **FastAPI**: Automatic API documentation, async support, type validation
- **PostgreSQL**: ACID compliance, complex queries, production reliability
- **JWT Authentication**: Stateless, scalable, secure token-based auth
- **CrewAI**: Flexible AI agent framework with custom prompt support
- **React**: Component-based UI, modern development patterns
- **Redis**: Optional caching layer with graceful fallback

### **Security Implementations**
- **Rate Limiting**: Custom middleware with IP-based tracking
- **Input Validation**: Pydantic schemas with type checking
- **File Security**: MIME type validation, size limits, path sanitization
- **SQL Injection Prevention**: SQLAlchemy ORM with parameterized queries
- **XSS Protection**: Input sanitization and output encoding



##  **TROUBLESHOOTING**

### **Common Issues**
- **"Database connection failed"**: Update DATABASE_URL in .env
- **"OpenAI API error"**: Add valid OPENAI_API_KEY in .env
- **"Permission denied"**: Ensure you're logged in as admin for admin features
- **"File too large"**: Check MAX_FILE_SIZE_MB setting in .env
- **Frontend not loading**: Run `npm install` in frontend directory

### **Verification Steps**
1. **Backend Health**: Visit http://localhost:8001/health
2. **API Documentation**: Visit http://localhost:8001/docs
3. **Database Connection**: Check startup logs for "Database tables created successfully!"
4. **Frontend Build**: Ensure `npm start` completes without errors

---

