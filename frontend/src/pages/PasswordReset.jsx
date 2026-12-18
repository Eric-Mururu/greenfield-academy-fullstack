import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiFetch } from '../api/client';

export default function PasswordReset() {
  const [identifier, setIdentifier] = useState('');
  const [code, setCode] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [stage, setStage] = useState('request');
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  async function requestReset(event) {
    event.preventDefault();
    setLoading(true);
    setError('');
    setMessage('');
    try {
      const data = await apiFetch('/auth/password-reset/request/', {
        method: 'POST',
        body: { identifier },
        auth: false,
      });
      setMessage(data.message);
      setStage('confirm');
    } catch (err) {
      setError(err.data?.message || 'Could not request a password reset.');
    } finally {
      setLoading(false);
    }
  }

  async function confirmReset(event) {
    event.preventDefault();
    setLoading(true);
    setError('');
    try {
      await apiFetch('/auth/password-reset/confirm/', {
        method: 'POST',
        body: {
          identifier,
          code,
          new_password: newPassword,
        },
        auth: false,
      });
      navigate('/login', { replace: true });
    } catch (err) {
      setError(err.data?.message || 'Could not reset the password.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="page login-page">
      <div className="login-card">
        <h1>Password reset</h1>
        {stage === 'request' ? (
          <form onSubmit={requestReset}>
            <label htmlFor="reset-identifier">ID number, username or email</label>
            <input
              id="reset-identifier"
              value={identifier}
              onChange={(event) => setIdentifier(event.target.value)}
              required
            />
            <button className="btn btn-primary" type="submit" disabled={loading}>
              {loading ? 'Sending...' : 'Send reset code'}
            </button>
          </form>
        ) : (
          <form onSubmit={confirmReset}>
            <p>{message}</p>
            <label htmlFor="reset-code">Six-digit code</label>
            <input
              id="reset-code"
              value={code}
              onChange={(event) => setCode(event.target.value)}
              maxLength={6}
              required
            />
            <label htmlFor="reset-password">New password</label>
            <input
              id="reset-password"
              type="password"
              value={newPassword}
              onChange={(event) => setNewPassword(event.target.value)}
              required
            />
            <button className="btn btn-primary" type="submit" disabled={loading}>
              {loading ? 'Saving...' : 'Reset password'}
            </button>
          </form>
        )}
        {error && <p className="form-error">{error}</p>}
      </div>
    </section>
  );
}
