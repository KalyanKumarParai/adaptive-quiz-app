import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const Profile: React.FC = () => {
  const navigate = useNavigate();
  const { user, updateProfile } = useAuth();
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    first_name: '',
    last_name: '',
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    if (!user) {
      return;
    }

    setFormData({
      username: user.username || '',
      email: user.email || '',
      first_name: user.first_name || '',
      last_name: user.last_name || '',
    });
  }, [user]);

  const handleChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = event.target;
    setFormData((current) => ({ ...current, [name]: value }));
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError('');
    setSuccess('');

    try {
      await updateProfile(formData);
      setSuccess('Profile updated successfully.');
    } catch (err: any) {
      const fieldError =
        err.response?.data?.username?.[0] ||
        err.response?.data?.email?.[0] ||
        err.response?.data?.first_name?.[0] ||
        err.response?.data?.last_name?.[0];
      setError(fieldError || 'Unable to update your profile.');
    } finally {
      setSaving(false);
    }
  };

  const dashboardPath = user?.role === 'teacher' ? '/teacher-dashboard' : '/student-dashboard';

  return (
    <div className="page-shell narrow">
      <header className="page-header">
        <div>
          <p className="eyebrow">Profile</p>
          <h1>Manage your account details</h1>
          <p className="page-copy">Update the information your workspace uses for greetings, reports, and notifications.</p>
        </div>
        <div className="header-actions">
          <button className="btn btn-secondary" onClick={() => navigate(dashboardPath)}>
            Back to dashboard
          </button>
        </div>
      </header>

      {error ? <div className="alert error-alert">{error}</div> : null}
      {success ? <div className="alert success-alert">{success}</div> : null}

      <section className="panel">
        <div className="panel-header">
          <div>
            <h2>Personal information</h2>
            <p>Your role stays fixed, but you can edit the rest anytime.</p>
          </div>
          <span className="badge neutral">{user?.role}</span>
        </div>

        <form className="stack-form" onSubmit={handleSubmit}>
          <div className="form-row">
            <div className="form-group">
              <label htmlFor="first_name">First name</label>
              <input id="first_name" name="first_name" value={formData.first_name} onChange={handleChange} />
            </div>
            <div className="form-group">
              <label htmlFor="last_name">Last name</label>
              <input id="last_name" name="last_name" value={formData.last_name} onChange={handleChange} />
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="username">Username</label>
            <input id="username" name="username" value={formData.username} onChange={handleChange} required />
          </div>

          <div className="form-group">
            <label htmlFor="email">Email</label>
            <input id="email" name="email" type="email" value={formData.email} onChange={handleChange} required />
          </div>

          <button className="btn btn-primary" type="submit" disabled={saving}>
            {saving ? 'Saving...' : 'Save profile'}
          </button>
        </form>
      </section>
    </div>
  );
};

export default Profile;
