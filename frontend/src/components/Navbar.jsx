import { useEffect, useState } from 'react';
import { NavLink, Link, useLocation } from 'react-router-dom';
import { MapPin, Phone, Mail, UserCheck, GraduationCap, Menu, X } from 'lucide-react';
import { useSchool } from '../school/SchoolContext';
import { useAuth } from '../auth/AuthContext';

export default function Navbar() {
  const school = useSchool();
  const { role } = useAuth();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);
  const isLoggedIn = Boolean(role);
  const roleHomes = {
    STUDENT: '/portal',
    PARENT: '/parent',
    TEACHER: '/teacher',
    ADMIN: '/admin-home',
    BURSAR: '/staff',
  };
  const roleHome = roleHomes[role] || '/login';

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  return (
    <header className="site-header">
      {/* Top Navy Utility Bar */}
      <div className="top-bar">
        <div className="container top-bar-inner">
          <div className="top-contact">
            <span className="icon-text">
              <MapPin size={14} /> {school.address}
            </span>
            <span className="icon-text">
              <Phone size={14} /> {school.phone}
            </span>
            <span className="icon-text">
              <Mail size={14} /> {school.email}
            </span>
          </div>
          <div className="top-portals">
            <Link to={role === 'PARENT' ? roleHome : '/login'} className="icon-text">
              <UserCheck size={14} /> Parent Portal
            </Link>
            <Link to={isLoggedIn ? roleHome : '/login'} className="icon-text">
              <GraduationCap size={14} /> {isLoggedIn ? 'My Dashboard' : 'Student Login'}
            </Link>
          </div>
        </div>
      </div>

      {/* Main White Navigation Bar */}
      <div className="main-nav">
        <div className="container nav-inner">
          <Link to="/" className="brand">
            <div className="brand-crest">G</div>
            <div className="brand-text">
              <span className="brand-name">{school.name}</span>
              <span className="brand-sub">{school.motto}</span>
            </div>
          </Link>

          <button
            className="nav-toggle"
            type="button"
            aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((current) => !current)}
          >
            {menuOpen ? <X size={24} /> : <Menu size={24} />}
          </button>

          <nav className={menuOpen ? 'nav-menu nav-menu-open' : 'nav-menu'}>
            <ul className="nav-links">
              <li><NavLink to="/" end onClick={() => setMenuOpen(false)}>Home</NavLink></li>
              <li><NavLink to="/about" onClick={() => setMenuOpen(false)}>About Us</NavLink></li>
              <li><NavLink to="/admissions" onClick={() => setMenuOpen(false)}>Admissions</NavLink></li>
              <li><NavLink to="/portal" onClick={() => setMenuOpen(false)}>Student Portal</NavLink></li>
              {(role === 'BURSAR' || role === 'ADMIN') && (
                <li><NavLink to="/staff" onClick={() => setMenuOpen(false)}>Finance</NavLink></li>
              )}
              <li><NavLink to="/contact" onClick={() => setMenuOpen(false)}>Contact</NavLink></li>
            </ul>
          </nav>
          <Link to="/admissions" className="btn btn-gold nav-apply">APPLY NOW</Link>
        </div>
      </div>
    </header>
  );
}
