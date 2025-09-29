import React, { useState } from 'react';

const RegisterForm = ({ onRegister, onSwitchToLogin, error, setError }) => {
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
    <div className="auth-card">
      <h2>Create Account</h2>
      <p className="auth-subtitle">Join the financial analysis platform</p>

      <form onSubmit={handleSubmit} className="auth-form">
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
              Creating account...
            </>
          ) : (
            'Create Account'
          )}
        </button>
      </form>

      <div className="auth-switch">
        <p>
          Already have an account? {' '}
          <button 
            type="button" 
            className="link-btn"
            onClick={onSwitchToLogin}
          >
            Sign In
          </button>
        </p>
      </div>

      <div className="registration-note">
        <div className="note-card">
          <h4>Account Registration</h4>
          <p>
            New user accounts are created with <strong>Viewer</strong> permissions by default. 
            Contact your system administrator if you need additional access privileges.
          </p>
        </div>
      </div>
    </div>
  );
};

export default RegisterForm;