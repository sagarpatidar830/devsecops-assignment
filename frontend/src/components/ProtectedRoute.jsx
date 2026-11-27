import { Navigate } from 'react-router-dom';
import { useAuth } from '../AuthContext.jsx';

export default function ProtectedRoute({ children, roles }) {
  const { user, role } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(role)) {
    return <Navigate to={role === 'customer' ? '/' : '/staff'} replace />;
  }
  return children;
}
