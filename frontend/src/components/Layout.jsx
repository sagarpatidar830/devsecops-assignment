import { Link, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../AuthContext.jsx';

export default function Layout() {
  const { user, logout, role } = useAuth();
  const nav = useNavigate();

  function handleLogout() {
    logout();
    nav('/login');
  }

  return (
    <>
      <nav className="nav">
        <Link to={role === 'customer' ? '/' : '/staff'} className="nav-brand">
          🛒 Support Platform
        </Link>
        <div className="nav-links">
          {role === 'customer' && (
            <>
              <Link to="/">Dashboard</Link>
              <Link to="/tickets/new">New Ticket</Link>
            </>
          )}
          {(role === 'agent' || role === 'admin') && (
            <>
              <Link to="/staff">Tickets</Link>
            </>
          )}
          <span className="text-sm" style={{ color: '#aaa' }}>{user?.name}</span>
          <button className="btn-logout" onClick={handleLogout}>Logout</button>
        </div>
      </nav>
      <main className="main-content">
        <Outlet />
      </main>
    </>
  );
}
