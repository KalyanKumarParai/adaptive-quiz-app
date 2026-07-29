import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const Login: React.FC = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setError('');

    try {
      const user = await login(username, password);
      navigate(user.role === 'teacher' ? '/teacher-dashboard' : '/student-dashboard');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Invalid credentials');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-shell">
      <section className="hero-panel">
        <p className="eyebrow">Adaptive Quiz Platform</p>
        <h1>Assess smarter with real-time difficulty adaptation.</h1>
        <p className="hero-copy">
          Students get the right challenge level at the right moment. Teachers get clean analytics,
          progress tracking, and notification-driven follow-up.
        </p>
        <div className="hero-pills">
          <span>Secure login</span>
          <span>AI-style adaptation</span>
          <span>Teacher analytics</span>
        </div>
      </section>

      <section className="auth-card">
        <h2>Sign in</h2>
        <p className="auth-subtitle">Use your student or teacher account to continue.</p>
        <form onSubmit={handleSubmit} className="stack-form">
          <div className="form-group">
            <label htmlFor="username">Username</label>
            <input id="username" value={username} onChange={(e) => setUsername(e.target.value)} required />
          </div>
          <div className="form-group">
            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>
          {error ? <div className="alert error-alert">{error}</div> : null}
          <button type="submit" className="btn btn-primary btn-block" disabled={loading}>
            {loading ? 'Signing in...' : 'Login'}
          </button>
        </form>
        <p className="auth-footer">
          Need an account? <Link to="/register">Create one</Link>
        </p>
      </section>
    </div>
  );
};

export default Login;
