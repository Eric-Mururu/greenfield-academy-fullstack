import { NavLink, Link } from 'react-router-dom';
import { MapPin, Phone, Mail, UserCheck, GraduationCap } from 'lucide-react';
import { useSchool } from '../school/SchoolContext';
import { useAuth } from '../auth/AuthContext';

export default function Navbar() {
  const school = useSchool();
  const { role } = useAuth();
  const isLoggedIn = Boolean(role);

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
            <Link to={isLoggedIn ? '/portal' : '/portal/login'} className="icon-text">
              <UserCheck size={14} /> Parent Portal
            </Link>
            <Link to={isLoggedIn ? '/portal' : '/portal/login'} className="icon-text">
              <GraduationCap size={14} /> {isLoggedIn ? 'My CBC Portal' : 'Student Login'}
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

          <nav>
            <ul className="nav-links">
              <li><NavLink to="/" end>Home</NavLink></li>
              <li><NavLink to="/about">About Us</NavLink></li>
              <li><NavLink to="/admissions">Admissions</NavLink></li>
              <li><NavLink to="/portal">Student Portal</NavLink></li>
              <li><NavLink to="/contact">Contact</NavLink></li>
            </ul>
          </nav>
          <Link to="/admissions" className="btn btn-gold">APPLY NOW</Link>
        </div>
      </div>
    </header>
  );
}
