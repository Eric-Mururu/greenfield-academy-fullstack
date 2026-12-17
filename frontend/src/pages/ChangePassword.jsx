
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiFetch } from '../api/client';
import { useAuth } from '../auth/AuthContext';

export default function ChangePassword() {
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const navigate = useNavigate();
  const { refreshUser } = useAuth();

  async function submit(event) {
    event.preventDefault();
    setLoading(true);
    setError('');

    try {
      await apiFetch('/auth/change-password/', {
        method: 'POST',
        body: {
          old_password: oldPassword,
          new_password: newPassword,
        },
      });

      const updatedUser = await refreshUser();

      if (updatedUser.must_change_password) {
        setError('Password changed, but the account still requires a password update. Please contact the administrator.');
        return;
      }

      const homes = {
        STUDENT: '/portal',
        PARENT: '/parent',
        TEACHER: '/teacher',
        ADMIN: '/admin-home',
        BURSAR: '/staff',
      };

      navigate(homes[updatedUser.role] || '/login', { replace: true });

    } catch (err) {
      setError(
        err.data?.message ||
        'Password change could not be completed. Please try again.'
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="page login-page">
      <div className="login-card">
        <h1>Choose a new password</h1>

        <form onSubmit={submit}>
          <label>
            Current password
            <input
              type="password"
              value={oldPassword}
              onChange={(e) => setOldPassword(e.target.value)}
              required
            />
          </label>

          <label>
            New password
            <input
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              required
            />
          </label>

          {error && <p className="form-error">{error}</p>}

          <button
            className="btn btn-primary"
            type="submit"
            disabled={loading}
          >
            {loading ? 'Saving...' : 'Change password'}
          </button>
        </form>
      </div>
    </section>
  );
}
