import { NavLink, Link } from 'react-router-dom';
import { MapPin, Phone, Mail, UserCheck, GraduationCap } from 'lucide-react';

export default function Navbar() {
  return (
    <header className="site-header">
      {/* Top Navy Utility Bar */}
      <div className="top-bar">
        <div className="container top-bar-inner">
          <div className="top-contact">
            <span className="icon-text">
              <MapPin size={14} /> 123 Education Lane, Knowledge City
            </span>
            <span className="icon-text">
              <Phone size={14} /> +254 700 123 456
            </span>
            <span className="icon-text">
              <Mail size={14} /> info@greenfieldacademy.ac.ke
            </span>
          </div>
          <div className="top-portals">
            <Link to="/contact" className="icon-text">
              <UserCheck size={14} /> Parent Portal
            </Link>
            <Link to="/contact" className="icon-text">
              <GraduationCap size={14} /> Student Login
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
              <span className="brand-name">GREENFIELD ACADEMY</span>
              <span className="brand-sub">INTERNATIONAL SCHOOL</span>
            </div>
          </Link>

          <nav>
            <ul className="nav-links">
              <li><NavLink to="/" end>Home</NavLink></li>
              <li><NavLink to="/about">About Us</NavLink></li>
              <li><NavLink to="/contact">Contact</NavLink></li>
            </ul>
          </nav>
          <Link to="/admissions" className="btn btn-gold">APPLY NOW</Link>
        </div>
      </div>
    </header>
  );
}