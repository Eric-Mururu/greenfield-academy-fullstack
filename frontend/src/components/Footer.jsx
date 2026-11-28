import { useState } from 'react';
import { Link } from 'react-router-dom';
import { MapPin, Phone, Mail, Send } from 'lucide-react';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api';

export default function Footer() {
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState({ type: '', message: '' });

  async function handleNewsletterSubmit(e) {
    e.preventDefault();
    setFeedback({ type: '', message: '' });
    setLoading(true);

    try {
      const response = await fetch(`${API_BASE}/newsletter/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email }),
      });

      const data = await response.json();

      if (response.ok) {
        setFeedback({
          type: 'success',
          message: data.message || 'Subscribed to the Greenfield Academy newsletter.',
        });
        setEmail('');
      } else {
        const errorMsg =
          data?.errors?.email?.[0] || data.message || 'Could not subscribe.';
        setFeedback({
          type: 'error',
          message: errorMsg,
        });
      }
    } catch {
      setFeedback({
        type: 'error',
        message: 'Cannot connect to server. Check that Django is running.',
      });
    } finally {
      setLoading(false);
    }
  }

  return (
    <footer className="site-footer">
      <div className="container footer-grid">
        <div className="footer-brand">
          <div className="brand light">
            <div className="brand-crest">G</div>
            <div className="brand-text">
              <span className="brand-name">GREENFIELD ACADEMY</span>
              <span className="brand-sub">INTERNATIONAL SCHOOL</span>
            </div>
          </div>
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
              <span>123 Education Lane, Knowledge City</span>
            </li>
            <li className="icon-text">
              <Phone size={15} className="footer-icon" />
              <span>+254 700 123 456</span>
            </li>
            <li className="icon-text">
              <Mail size={15} className="footer-icon" />
              <span>info@greenfieldacademy.ac.ke</span>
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
        <p>© {new Date().getFullYear()} Greenfield Academy. All Rights Reserved.</p>
      </div>
    </footer>
  );
}