import React, { useState, useEffect } from 'react';
import axios from 'axios';
import LoginForm from './components/LoginForm';
import RegisterForm from './components/RegisterForm';
import Dashboard from './components/Dashboard';
import FirstAdminSetup from './components/FirstAdminSetup';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8001';

function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showLogin, setShowLogin] = useState(true);
  const [needsFirstAdmin, setNeedsFirstAdmin] = useState(false);
  const [error, setError] = useState('');
  
  // Check authentication and first admin status on load
  useEffect(() => {
    checkAuthStatus();
  }, []);
  
  const checkAuthStatus = async () => {
    const token = localStorage.getItem('token');
    
    if (token) {
      try {
        // Verify token and get user info
        const response = await axios.get(`${API_BASE}/auth/me`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        setUser(response.data);
      } catch (err) {
        // Token invalid, remove it
        localStorage.removeItem('token');
        setUser(null);
      }
    }
    
    // Check if first admin setup is needed
    try {
      const response = await axios.get(`${API_BASE}/`);
      // Check if system needs first admin setup
      setNeedsFirstAdmin(response.data.requires_first_admin === true);
    } catch (err) {
      console.error('Failed to check system status:', err);
    }
    
    setLoading(false);
  };
  
  const handleLogin = async (email, password) => {
    try {
      const response = await axios.post(`${API_BASE}/auth/login`, {
        email, // Backend expects email field for login
        password
      });
      
      const { access_token, token_type } = response.data;
      localStorage.setItem('token', access_token);
      
      // Get user info after login
      const userResponse = await axios.get(`${API_BASE}/auth/me`, {
        headers: { 'Authorization': `Bearer ${access_token}` }
      });
      setUser(userResponse.data);
      setError('');
    } catch (err) {
      let errorMessage = 'Login failed';
      if (err.response?.data?.detail) {
        if (typeof err.response.data.detail === 'string') {
          errorMessage = err.response.data.detail;
        } else if (Array.isArray(err.response.data.detail)) {
          errorMessage = err.response.data.detail.map(e => e.msg || e.message || JSON.stringify(e)).join(', ');
        } else {
          errorMessage = JSON.stringify(err.response.data.detail);
        }
      }
      setError(errorMessage);
      throw err;
    }
  };
  
  const handleRegister = async (email, password, fullName, username) => {
    try {
      const registrationData = {
        username: username,
        email,
        password,
        full_name: fullName
        // No role field - let backend decide based on system state
      };
      
      const response = await axios.post(`${API_BASE}/auth/register`, registrationData);
      
      // Registration successful, now login to get token
      const loginResponse = await axios.post(`${API_BASE}/auth/login`, {
        email, // Login uses email
        password
      });
      
      const { access_token } = loginResponse.data;
      localStorage.setItem('token', access_token);
      
      // Get user info
      const userResponse = await axios.get(`${API_BASE}/auth/me`, {
        headers: { 'Authorization': `Bearer ${access_token}` }
      });
      setUser(userResponse.data);
      setError('');
      setNeedsFirstAdmin(false);
    } catch (err) {
      let errorMessage = 'Registration failed';
      if (err.response?.data?.detail) {
        if (typeof err.response.data.detail === 'string') {
          errorMessage = err.response.data.detail;
        } else if (Array.isArray(err.response.data.detail)) {
          errorMessage = err.response.data.detail.map(e => e.msg || e.message || JSON.stringify(e)).join(', ');
        } else {
          errorMessage = JSON.stringify(err.response.data.detail);
        }
      }
      setError(errorMessage);
      throw err;
    }
  };
  
  const handleLogout = () => {
    localStorage.removeItem('token');
    setUser(null);
    setShowLogin(true);
  };
  
  if (loading) {
    return (
      <div className="loading-screen">
        <div className="loading-spinner"></div>
        <p>Loading Financial Document Analyzer...</p>
      </div>
    );
  }

  // Show first admin setup if needed
  if (needsFirstAdmin) {
    return (
      <FirstAdminSetup 
        onRegister={handleRegister}
        error={error}
        setError={setError}
      />
    );
  }
  
  // Show authentication forms if not logged in
  if (!user) {
    return (
      <div className="auth-container">
        <div className="auth-header">
          <h1>Financial Document Analyzer</h1>
          
        </div>
        
        {showLogin ? (
          <LoginForm 
            onLogin={handleLogin}
            onSwitchToRegister={() => setShowLogin(false)}
            error={error}
            setError={setError}
          />
        ) : (
          <RegisterForm 
            onRegister={handleRegister}
            onSwitchToLogin={() => setShowLogin(true)}
            error={error}
            setError={setError}
          />
        )}
      </div>
    );
  }

  // Show main dashboard for authenticated users
  return (
    <Dashboard 
      user={user}
      onLogout={handleLogout}
      apiBase={API_BASE}
    />
  );
}

export default App;