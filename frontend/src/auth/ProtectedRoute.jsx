import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from './AuthContext';

export default function ProtectedRoute({ allowedRoles, children }) {
  const { role, user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <div className="page"><p>Loading...</p></div>;
  if (!role) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (user?.must_change_password && location.pathname !== '/change-password') {
    return <Navigate to="/change-password" replace />;
  }
  if (!allowedRoles.includes(role)) {
    const homes = {
      STUDENT: '/portal',
      PARENT: '/parent',
      TEACHER: '/teacher',
      ADMIN: '/admin-home',
      BURSAR: '/staff',
    };
    return <Navigate to={homes[role] || '/login'} replace />;
  }
  return children;
}
