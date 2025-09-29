import React, { useState } from 'react';

const LoginForm = ({ onLogin, onSwitchToRegister, error, setError }) => {
  const [formData, setFormData] = useState({
    email: '',
    password: ''
  });
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      await onLogin(formData.email, formData.password);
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
    <div className="auth-card">
      <h2>Sign In</h2>
      <p className="auth-subtitle">Access your financial analysis dashboard</p>

      <form onSubmit={handleSubmit} className="auth-form">
        <div className="form-group">
          <label htmlFor="email">Email Address</label>
          <input
            type="email"
            id="email"
            name="email"
            value={formData.email}
            onChange={handleChange}
            required
            placeholder="Enter your email"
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
            placeholder="Enter your password"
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
              Signing in...
            </>
          ) : (
            'Sign In'
          )}
        </button>
      </form>

      <div className="auth-switch">
        <p>
          Don't have an account? {' '}
          <button 
            type="button" 
            className="link-btn"
            onClick={onSwitchToRegister}
          >
            Create Account
          </button>
        </p>
      </div>

      <div className="system-info">
        <h4>System Access Levels</h4>
        <div className="access-levels">
          <div className="access-level">
            
          </div>
          <div className="access-level">
            <strong>Viewer:</strong> Document analysis and viewing capabilities
          </div>
        </div>
      </div>
    </div>
  );
};

export default LoginForm;