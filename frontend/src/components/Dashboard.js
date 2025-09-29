import React, { useState, useEffect } from 'react';
import axios from 'axios';

// Main dashboard component for logged-in users
const Dashboard = ({ user, onLogout, apiBase }) => {
  const [activeTab, setActiveTab] = useState('upload');
  const [selectedFile, setSelectedFile] = useState(null);
  const [query, setQuery] = useState('Analyze this financial document for key metrics and insights');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [error, setError] = useState('');
  const [uploadProgress, setUploadProgress] = useState(0);
  const [documents, setDocuments] = useState([]);
  const [analyses, setAnalyses] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [showAddUser, setShowAddUser] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [newUser, setNewUser] = useState({
    username: '',
    email: '',
    password: '',
    full_name: '',
    role: 'viewer'
  });

  // Load user, document, and analysis data when user changes
  useEffect(() => {
    if (user?.role === 'admin') {
      loadUsers();
    }
    loadDocuments();
    loadAnalyses();
  }, [user]);

  // Helper to get auth headers for API requests
  const getAuthHeaders = () => ({
    'Authorization': `Bearer ${localStorage.getItem('token')}`
  });

  // Admin: load all users
  const loadUsers = async () => {
    try {
      const response = await axios.get(`${apiBase}/admin/users`, {
        headers: getAuthHeaders()
      });
      setUsers(response.data);
    } catch (err) {
      console.error('Failed to load users:', err);
    }
  };

  // Load user's documents, optionally filtered by search
  const loadDocuments = async (search = '') => {
    try {
      const params = {};
      if (search) {
        params.search = search;
      }
      
      const response = await axios.get(`${apiBase}/documents`, {
        headers: getAuthHeaders(),
        params
      });
      setDocuments(response.data);
    } catch (err) {
      console.error('Failed to load documents:', err);
    }
  };

  // Fetch full analysis details for a given analysis ID
  const loadDetailedAnalysis = async (analysisId) => {
    try {
      const response = await axios.get(`${apiBase}/analyses/${analysisId}`, {
        headers: getAuthHeaders()
      });
      
     
      setAnalysisResult({
        ...analysisResult,
        analysis_result: response.data.analysis_result,
        query: response.data.query,
        status: response.data.status,
        analysis_id: response.data.id
      });
    } catch (err) {
      console.error('Failed to load detailed analysis:', err);
    }
  };

  // Load all analyses for the current user
  const loadAnalyses = async () => {
    try {
      const response = await axios.get(`${apiBase}/analyses`, {
        headers: getAuthHeaders()
      });
      setAnalyses(response.data);
    } catch (err) {
      console.error('Failed to load analyses:', err);
    }
  };

  // Handle file selection from file input
  const handleFileSelect = (event) => {
    const file = event.target.files[0];
    if (file && file.type === 'application/pdf') {
      setSelectedFile(file);
      setError('');
    } else {
      setError('Please select a valid PDF file');
      setSelectedFile(null);
    }
  };

  // Handle drag-and-drop file upload
  const handleDrop = (event) => {
    event.preventDefault();
    const file = event.dataTransfer.files[0];
    if (file && file.type === 'application/pdf') {
      setSelectedFile(file);
      setError('');
    } else {
      setError('Please select a valid PDF file');
    }
  };

  // Prevent default drag-over behavior
  const handleDragOver = (event) => {
    event.preventDefault();
  };

  // Analyze a built-in sample PDF (for demo/testing)
  const testExistingPDF = async () => {
    setIsAnalyzing(true);
    setError('');
    
    try {
      const formData = new FormData();
      formData.append('path', 'data/TSLA-Q2-2025-Update.pdf');
      formData.append('query', query);
      
      const response = await axios.post(`${apiBase}/analyze/sample`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
          ...getAuthHeaders()
        }
      });
      
      setAnalysisResult(response.data);
      setActiveTab('results');
      loadAnalyses();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to analyze document');
    } finally {
      setIsAnalyzing(false);
    }
  };

  // Upload and analyze the selected PDF file
  const analyzeFile = async () => {
    if (!selectedFile) {
      setError('Please select a file first');
      return;
    }

    setIsAnalyzing(true);
    setError('');
    setUploadProgress(0);

    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('query', query);

    try {
      const response = await axios.post(`${apiBase}/analyze`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
          ...getAuthHeaders()
        },
        onUploadProgress: (progressEvent) => {
          const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          setUploadProgress(progress);
        },
      });

      setAnalysisResult(response.data);
      setActiveTab('results');
      loadDocuments();
      loadAnalyses();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to analyze document');
    } finally {
      setIsAnalyzing(false);
      setUploadProgress(0);
    }
  };

  // Export the current analysis result as JSON or TXT
  const exportAnalysis = async (format = 'json') => {
    if (!analysisResult || !analysisResult.analysis_id) {
      
      const dataStr = JSON.stringify(analysisResult, null, 2);
      const dataUri = 'data:application/json;charset=utf-8,'+ encodeURIComponent(dataStr);
      const exportFileDefaultName = `financial-analysis-${Date.now()}.json`;
      const linkElement = document.createElement('a');
      linkElement.setAttribute('href', dataUri);
      linkElement.setAttribute('download', exportFileDefaultName);
      linkElement.click();
      return;
    }

    try {
      const response = await axios.get(
        `${apiBase}/analyses/${analysisResult.analysis_id}/export?format=${format}`,
        {
          headers: getAuthHeaders(),
          responseType: 'blob'
        }
      );

      
      const blob = new Blob([response.data]);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      
      const contentDisposition = response.headers['content-disposition'];
      let filename = `analysis_${analysisResult.analysis_id}.${format}`;
      if (contentDisposition) {
        const matches = contentDisposition.match(/filename=(.+)/);
        if (matches) filename = matches[1].replace(/"/g, '');
      }
      
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      
    } catch (err) {
      console.error('Export failed:', err);
      setError('Failed to export analysis');
    }
  };

  // Search documents by filename
  const handleSearch = (e) => {
    e.preventDefault();
    loadDocuments(searchTerm);
  };

  // Clear the search input and reload all documents
  const clearSearch = () => {
    setSearchTerm('');
    loadDocuments('');
  };

  // Admin: handle new user creation
  const handleAddUser = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const response = await axios.post(`${apiBase}/auth/register`, {
        username: newUser.username,
        email: newUser.email,
        password: newUser.password,
        full_name: newUser.full_name,
        role: newUser.role
      }, {
        headers: getAuthHeaders()
      });

      
      setNewUser({
        username: '',
        email: '',
        password: '',
        full_name: '',
        role: 'viewer'
      });
      setShowAddUser(false);
      loadUsers();
      alert('User created successfully!');
    } catch (err) {
      let errorMessage = 'Failed to create user';
      if (err.response?.data?.detail) {
        if (typeof err.response.data.detail === 'string') {
          errorMessage = err.response.data.detail;
        } else if (Array.isArray(err.response.data.detail)) {
          errorMessage = err.response.data.detail.map(e => e.msg || e.message || JSON.stringify(e)).join(', ');
        }
      }
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  // Handle changes in the add-user form fields
  const handleUserInputChange = (e) => {
    setNewUser({
      ...newUser,
      [e.target.name]: e.target.value
    });
  };

  // Render the dashboard UI
  return (
    <div className="dashboard">
      
      <header className="dashboard-header">
        <div className="container">
          <div className="header-content">
            <div className="header-left">
              <h1>Financial Document Analyzer</h1>
              <p>Professional AI-powered analysis platform</p>
            </div>
            <div className="header-right">
              <div className="user-info">
                <span className="user-name">{user.full_name}</span>
                <span className={`role-badge ${user.role}`}>{user.role.toUpperCase()}</span>
                <button onClick={onLogout} className="btn btn-secondary btn-sm">
                  Sign Out
                </button>
              </div>
            </div>
          </div>
        </div>
      </header>

      <div className="container">
       
        <div className="nav-tabs">
          <div 
            className={`nav-tab ${activeTab === 'upload' ? 'active' : ''}`}
            onClick={() => setActiveTab('upload')}
          >
            Analysis
          </div>
          <div 
            className={`nav-tab ${activeTab === 'results' ? 'active' : ''}`}
            onClick={() => setActiveTab('results')}
          >
            Results
          </div>
          <div 
            className={`nav-tab ${activeTab === 'history' ? 'active' : ''}`}
            onClick={() => setActiveTab('history')}
          >
            History
          </div>
          {user.role === 'admin' && (
            <div 
              className={`nav-tab ${activeTab === 'admin' ? 'active' : ''}`}
              onClick={() => setActiveTab('admin')}
            >
              Administration
            </div>
          )}
        </div>

        
        {activeTab === 'upload' && (
          <div className="card">
            <h2>Financial Document Analysis</h2>
            
            <div className="form-group">
              <label htmlFor="query">Analysis Query:</label>
              <textarea
                id="query"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Enter your analysis query..."
                className="form-textarea"
              />
            </div>

            <div className="analysis-options">
              <div className="option-section">
                <h3>Option 1: Test with Sample Document</h3>
                <p className="option-description">
                  Test the system with the existing Tesla Q2 2025 financial update
                </p>
                <button
                  onClick={testExistingPDF}
                  disabled={isAnalyzing}
                  className="btn btn-primary"
                >
                  {isAnalyzing ? <span className="loading"></span> : 'Analyze Sample Document'}
                </button>
              </div>

              <div className="option-divider">
                <span>OR</span>
              </div>

              <div className="option-section">
                <h3>Option 2: Upload New Document</h3>
                
                <div
                  className="upload-area"
                  onDrop={handleDrop}
                  onDragOver={handleDragOver}
                  onClick={() => document.getElementById('fileInput').click()}
                >
                  <input
                    id="fileInput"
                    type="file"
                    accept=".pdf"
                    onChange={handleFileSelect}
                    style={{ display: 'none' }}
                  />
                  
                  {selectedFile ? (
                    <div>
                      <p><strong>Selected:</strong> {selectedFile.name}</p>
                      <p className="file-size">
                        Size: {(selectedFile.size / 1024 / 1024).toFixed(2)} MB
                      </p>
                    </div>
                  ) : (
                    <div>
                      <p><strong>Click to select a PDF file</strong></p>
                      <p className="upload-hint">or drag and drop it here</p>
                    </div>
                  )}
                </div>

                {uploadProgress > 0 && (
                  <div className="progress-bar">
                    <div className="progress-fill" style={{ width: `${uploadProgress}%` }}></div>
                  </div>
                )}

                <button
                  onClick={analyzeFile}
                  disabled={!selectedFile || isAnalyzing}
                  className="btn btn-primary"
                  style={{ marginTop: '16px' }}
                >
                  {isAnalyzing ? <span className="loading"></span> : 'Upload & Analyze Document'}
                </button>
              </div>
            </div>

            {error && (
              <div className="error">
                <strong>Error:</strong> {typeof error === 'string' ? error : JSON.stringify(error)}
              </div>
            )}
          </div>
        )}

        
        {activeTab === 'results' && (
          <div className="card">
            <div className="results-header">
              <h2>Analysis Results</h2>
              {analysisResult && (
                <div className="export-section">
                  <button 
                    onClick={() => exportAnalysis('json')} 
                    className="btn btn-secondary"
                  >
                    Export JSON
                  </button>
                  <button 
                    onClick={() => exportAnalysis('txt')} 
                    className="btn btn-secondary"
                  >
                    Export TXT
                  </button>
                  {analysisResult.analysis_id && !analysisResult.analysis_result && (
                    <button 
                      onClick={() => loadDetailedAnalysis(analysisResult.analysis_id)} 
                      className="btn btn-primary"
                    >
                      Load Full Analysis
                    </button>
                  )}
                </div>
              )}
            </div>
            
            {analysisResult ? (
              <div className="analysis-result">
                <div className="result-metadata">
                  <div className="metadata-grid">
                    <div className="metadata-item">
                      <label>Status:</label>
                      <span className="status-success">{analysisResult.status || 'COMPLETED'}</span>
                    </div>
                    <div className="metadata-item">
                      <label>File:</label>
                      <span>{analysisResult.file_processed || 'N/A'}</span>
                    </div>
                    <div className="metadata-item">
                      <label>Processing Time:</label>
                      <span>{analysisResult.processing_time || analysisResult.processing_time_seconds || 'N/A'}s</span>
                    </div>
                    <div className="metadata-item">
                      <label>Document ID:</label>
                      <span>{analysisResult.document_id || 'N/A'}</span>
                    </div>
                  </div>
                </div>

                <div className="result-content">
                  <h3>Query:</h3>
                  <div className="query-display">{analysisResult.query || 'No query available'}</div>
                  
                  <h3>Analysis:</h3>
                  <div className="analysis-content">
                    {analysisResult.result || analysisResult.analysis_result || analysisResult.analysis || 'No analysis result available'}
                  </div>
                </div>
              </div>
            ) : (
              <div className="empty-state">
                <p>No analysis results yet. Upload and analyze a document to see results here.</p>
              </div>
            )}
          </div>
        )}

        
        {activeTab === 'history' && (
          <div className="card">
            <h2>Analysis History</h2>
            
            
            <div className="search-section">
              <form onSubmit={handleSearch} className="search-form">
                <input
                  type="text"
                  placeholder="Search documents by filename..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="search-input"
                />
                <button type="submit" className="btn btn-primary btn-sm">Search</button>
                {searchTerm && (
                  <button type="button" onClick={clearSearch} className="btn btn-secondary btn-sm">
                    Clear
                  </button>
                )}
              </form>
            </div>
            
            {analyses.length > 0 ? (
              <div className="history-list">
                {analyses.map((analysis) => (
                  <div key={analysis.id} className="history-item">
                    <div className="history-header">
                      <h4>{analysis.query}</h4>
                      <span className="history-date">
                        {new Date(analysis.created_at).toLocaleDateString()}
                      </span>
                    </div>
                    <div className="history-details">
                      <p><strong>File:</strong> {analysis.document?.filename || 'N/A'}</p>
                      <p><strong>Status:</strong> {analysis.status}</p>
                      {analysis.processing_time && (
                        <p><strong>Processing Time:</strong> {analysis.processing_time}s</p>
                      )}
                    </div>
                    <div className="history-actions">
                      <button 
                        onClick={() => {
                          setAnalysisResult({
                            analysis_id: analysis.id,
                            query: analysis.query,
                            status: analysis.status,
                            document_id: analysis.document_id,
                            analysis_result: analysis.analysis_result
                          });
                          setActiveTab('results');
                        }}
                        className="btn btn-primary btn-sm"
                      >
                        View Results
                      </button>
                      <button 
                        onClick={() => exportAnalysis('json')}
                        className="btn btn-secondary btn-sm"
                        disabled={!analysis.id}
                      >
                        Export JSON
                      </button>
                      <button 
                        onClick={() => exportAnalysis('txt')}
                        className="btn btn-secondary btn-sm"
                        disabled={!analysis.id}
                      >
                        Export TXT
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="empty-state">
                <p>No analysis history found.</p>
              </div>
            )}
          </div>
        )}

        
        {user.role === 'admin' && activeTab === 'admin' && (
          <div className="card">
            <h2>System Administration</h2>
            
            <div className="admin-sections">
              <div className="admin-section">
                <h3>User Management</h3>
                <div className="users-list">
                  {users.map((u) => (
                    <div key={u.id} className="user-item">
                      <div className="user-info">
                        <strong>{u.full_name}</strong>
                        <span className="user-email">{u.email}</span>
                        <span className={`role-badge ${u.role}`}>{u.role}</span>
                      </div>
                      <div className="user-meta">
                        <span className="user-date">
                          Joined: {new Date(u.created_at).toLocaleDateString()}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
                
                <div className="add-user-section">
                  <button 
                    className="btn btn-primary"
                    onClick={() => setShowAddUser(!showAddUser)}
                    disabled={loading}
                  >
                    {showAddUser ? 'Cancel' : 'Add New User'}
                  </button>
                  
                  {showAddUser && (
                    <form onSubmit={handleAddUser} className="add-user-form">
                      <div className="form-grid">
                        <div className="form-group">
                          <label htmlFor="username">Username</label>
                          <input
                            type="text"
                            id="username"
                            name="username"
                            value={newUser.username}
                            onChange={handleUserInputChange}
                            required
                            placeholder="Enter username"
                          />
                        </div>
                        
                        <div className="form-group">
                          <label htmlFor="email">Email</label>
                          <input
                            type="email"
                            id="email"
                            name="email"
                            value={newUser.email}
                            onChange={handleUserInputChange}
                            required
                            placeholder="Enter email address"
                          />
                        </div>
                        
                        <div className="form-group">
                          <label htmlFor="full_name">Full Name</label>
                          <input
                            type="text"
                            id="full_name"
                            name="full_name"
                            value={newUser.full_name}
                            onChange={handleUserInputChange}
                            required
                            placeholder="Enter full name"
                          />
                        </div>
                        
                        <div className="form-group">
                          <label htmlFor="password">Password</label>
                          <input
                            type="password"
                            id="password"
                            name="password"
                            value={newUser.password}
                            onChange={handleUserInputChange}
                            required
                            placeholder="Enter password"
                            minLength="6"
                          />
                        </div>
                        
                        <div className="form-group">
                          <label htmlFor="role">Role</label>
                          <select
                            id="role"
                            name="role"
                            value={newUser.role}
                            onChange={handleUserInputChange}
                            required
                          >
                            <option value="viewer">Viewer</option>
                            <option value="admin">Admin</option>
                          </select>
                        </div>
                      </div>
                      
                      <div className="form-actions">
                        <button 
                          type="submit" 
                          className="btn btn-success"
                          disabled={loading}
                        >
                          {loading ? 'Creating User...' : 'Create User'}
                        </button>
                        <button 
                          type="button" 
                          className="btn btn-secondary"
                          onClick={() => setShowAddUser(false)}
                          disabled={loading}
                        >
                          Cancel
                        </button>
                      </div>
                    </form>
                  )}
                </div>
              </div>

              <div className="admin-section">
                <h3>System Statistics</h3>
                <div className="stats-grid">
                  <div className="stat-item">
                    <span className="stat-number">{users.length}</span>
                    <span className="stat-label">Total Users</span>
                  </div>
                  <div className="stat-item">
                    <span className="stat-number">{documents.length}</span>
                    <span className="stat-label">Documents</span>
                  </div>
                  <div className="stat-item">
                    <span className="stat-number">{analyses.length}</span>
                    <span className="stat-label">Analyses</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default Dashboard;