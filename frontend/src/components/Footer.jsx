import { useState } from 'react';
import { Link } from 'react-router-dom';
import { MapPin, Phone, Mail, Send } from 'lucide-react';
import { useSchool } from '../school/SchoolContext';
import { apiFetch } from '../api/client';

export default function Footer() {
  const school = useSchool();
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState({ type: '', message: '' });

  async function handleNewsletterSubmit(e) {
    e.preventDefault();
    setFeedback({ type: '', message: '' });
    setLoading(true);

    try {
      const data = await apiFetch('/newsletter/', {
        method: 'POST',
        body: { email },
        auth: false,
      });
      setFeedback({
        type: 'success',
        message: data.message || `Subscribed to the ${school.name} newsletter.`,
      });
      setEmail('');
    } catch (err) {
      const errorMsg = err.data?.errors?.email?.[0] || err.data?.message || 'Could not subscribe.';
      setFeedback({
        type: 'error',
        message: errorMsg,
      });
    } finally {
      setLoading(false);
    }
  }

  function handleLogoClick() {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  return (
    <footer className="site-footer">
      <div className="container footer-grid">
        <div className="footer-brand">
          <Link to="/" className="brand light" onClick={handleLogoClick}>
            <div className="brand-crest">G</div>
            <div className="brand-text">
              <span className="brand-name">GREENFIELD ACADEMY</span>
              <span className="brand-sub">INTERNATIONAL SCHOOL</span>
            </div>
          </Link>
          <p>Inspiring minds. Shaping futures. Building a better tomorrow.</p>
        </div>

        <div>
          <h4>QUICK LINKS</h4>
          <ul>
            <li><Link to="/">Home</Link></li>
            <li><Link to="/about">About Us</Link></li>
            <li><Link to="/admissions">Admissions</Link></li>
            <li><Link to="/contact">Contact Us</Link></li>
          </ul>
        </div>

        <div>
          <h4>CONTACT US</h4>
          <ul className="footer-contact">
            <li className="icon-text">
              <MapPin size={15} className="footer-icon" />
              <span>{school.address}</span>
            </li>
            <li className="icon-text">
              <Phone size={15} className="footer-icon" />
              <span>{school.phone}</span>
            </li>
            <li className="icon-text">
              <Mail size={15} className="footer-icon" />
              <span>{school.email}</span>
            </li>
          </ul>
        </div>

        <div>
          <h4>NEWSLETTER</h4>
          <p>Stay updated with our latest news and events.</p>
          <form className="newsletter-form" onSubmit={handleNewsletterSubmit}>
            <input
              type="email"
              placeholder="Enter your email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={loading}
              required
            />
            <button type="submit" aria-label="Subscribe" disabled={loading}>
              <Send size={16} />
            </button>
          </form>
          {feedback.message && (
            <p
              style={{
                marginTop: '6px',
                fontSize: '0.8rem',
                color: feedback.type === 'success' ? '#4ade80' : '#f87171',
              }}
            >
              {feedback.message}
            </p>
          )}
        </div>
      </div>

      <div className="footer-bottom">
        <p>© {new Date().getFullYear()} {school.name}. All Rights Reserved.</p>
      </div>
    </footer>
  );
}