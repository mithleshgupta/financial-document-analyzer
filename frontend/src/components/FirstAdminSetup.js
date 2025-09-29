import React, { useState } from 'react';

const FirstAdminSetup = ({ onRegister, error, setError }) => {
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
    confirmPassword: '',
    fullName: ''
  });
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (formData.password !== formData.confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    if (formData.password.length < 8) {
      setError('Password must be at least 8 characters long');
      return;
    }

    setLoading(true);
    try {
      await onRegister(formData.email, formData.password, formData.fullName, formData.username);
    } catch (err) {
      // Error handled by parent
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value
    });
  };

  return (
    <div className="auth-container">
      <div className="auth-card">
        <div className="auth-header">
          <h1>Financial Document Analyzer</h1>
          <p>System Setup Required</p>
        </div>

        <div className="setup-notice">
          <h2>First Time Setup</h2>
          <p>
            This is the first time the system is being accessed. 
            Please create the first administrator account to get started.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="auth-form">
          <h3>Create Administrator Account</h3>
          
          <div className="form-group">
            <label htmlFor="fullName">Full Name</label>
            <input
              type="text"
              id="fullName"
              name="fullName"
              value={formData.fullName}
              onChange={handleChange}
              required
              placeholder="Enter your full name"
            />
          </div>

          <div className="form-group">
            <label htmlFor="username">Username</label>
            <input
              type="text"
              id="username"
              name="username"
              value={formData.username}
              onChange={handleChange}
              required
              placeholder="Enter a unique username (alphanumeric only)"
              pattern="[a-zA-Z0-9]+"
              minLength="3"
            />
            <small style={{ color: '#6b7280', fontSize: '0.875rem' }}>
              Username must be at least 3 characters and contain only letters and numbers
            </small>
          </div>

          <div className="form-group">
            <label htmlFor="email">Email Address</label>
            <input
              type="email"
              id="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              required
              placeholder="Enter admin email"
            />
          </div>

          <div className="form-group">
            <label htmlFor="password">Password</label>
            <input
              type="password"
              id="password"
              name="password"
              value={formData.password}
              onChange={handleChange}
              required
              placeholder="Create a secure password"
              minLength="8"
            />
          </div>

          <div className="form-group">
            <label htmlFor="confirmPassword">Confirm Password</label>
            <input
              type="password"
              id="confirmPassword"
              name="confirmPassword"
              value={formData.confirmPassword}
              onChange={handleChange}
              required
              placeholder="Confirm your password"
              minLength="8"
            />
          </div>

          {error && (
            <div className="error">
              {typeof error === 'string' ? error : JSON.stringify(error)}
            </div>
          )}

          <button 
            type="submit" 
            className="btn btn-primary btn-full"
            disabled={loading}
          >
            {loading ? (
              <>
                <span className="loading"></span>
                Setting up Administrator...
              </>
            ) : (
              'Create Administrator Account'
            )}
          </button>
        </form>

        <div className="setup-info">
          <h4>What happens next?</h4>
          <ul>
            <li>Your administrator account will be created</li>
            <li>You'll be logged in automatically</li>
            <li>You can then create additional user accounts</li>
            <li>The system will be ready for financial document analysis</li>
          </ul>
        </div>
      </div>
    </div>
  );
};

export default FirstAdminSetup;