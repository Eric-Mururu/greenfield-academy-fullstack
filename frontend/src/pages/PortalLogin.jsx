import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';
import { useSchool } from '../school/SchoolContext';

export default function PortalLogin() {
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const school = useSchool();
  const navigate = useNavigate();

  return (
    <section className="page login-page">
      <div className="login-card">
        <h1>{school.name} sign in</h1>
        <form onSubmit={async (event) => {
          event.preventDefault();
          setLoading(true);
          setError('');
          try {
            const user = await login(identifier, password);
            const homes = {
              STUDENT: '/portal',
              PARENT: '/parent',
              TEACHER: '/teacher',
              ADMIN: '/admin-home',
              BURSAR: '/staff',
            };
            navigate(user.must_change_password ? '/change-password' : (homes[user.role] || '/'));
          } catch (err) {
            setError(err.data?.message || 'Sign-in failed.');
          } finally {
            setLoading(false);
          }
        }}>
          <label htmlFor="identifier">ID number, username or email</label>
          <input id="identifier" value={identifier} onChange={(e) => setIdentifier(e.target.value)} required />
          <label htmlFor="password">Password</label>
          <input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          {error && <p className="form-error">{error}</p>}
          <button className="btn btn-primary" type="submit" disabled={loading}>
            {loading ? 'Signing in...' : 'Sign in'}
          </button>
          <Link to="/password-reset">Forgot your password?</Link>
        </form>
      </div>
    </section>
  );
}
