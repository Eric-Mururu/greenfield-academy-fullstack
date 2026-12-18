import { useState } from 'react';
import { apiFetch } from '../api/client';

const INITIAL_FORM = {
  full_name: '',
  email: '',
  phone: '',
  subject: '',
  message: '',
};

export default function Contact() {
  const [formData, setFormData] = useState(INITIAL_FORM);
  const [loading, setLoading] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState('');

  // Updates whichever input changed using its `name` attribute
  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      await apiFetch('/contact/', {
        method: 'POST',
        body: formData,
        auth: false,
      });
      setSubmitted(true);
      setFormData(INITIAL_FORM);
    } catch (err) {
      const firstFieldError = err.data?.errors ? Object.values(err.data.errors)[0]?.[0] : null;
      setError(firstFieldError || err.data?.message || 'Cannot connect to server.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="page">
      <div className="contact-header">
        <h1>Contact Us</h1>
        <p>Have questions about admissions or programs? Send us a message.</p>
      </div>

      {submitted ? (
        <p className="success-msg">Thank you! Your inquiry has been received.</p>
      ) : (
        <form onSubmit={handleSubmit} className="contact-form">
          <input
            type="text"
            name="full_name"
            placeholder="Full Name"
            aria-label="Full name"
            value={formData.full_name}
            onChange={handleChange}
            disabled={loading}
            required
          />
          <input
            type="email"
            name="email"
            placeholder="Email Address"
            aria-label="Email address"
            value={formData.email}
            onChange={handleChange}
            disabled={loading}
            required
          />
          <input
            type="tel"
            name="phone"
            placeholder="Phone Number (Optional)"
            aria-label="Phone number"
            value={formData.phone}
            onChange={handleChange}
            disabled={loading}
          />
          <input
            type="text"
            name="subject"
            placeholder="Subject"
            aria-label="Subject"
            value={formData.subject}
            onChange={handleChange}
            disabled={loading}
            required
          />
          <textarea
            rows="4"
            name="message"
            placeholder="Your Message"
            aria-label="Your message"
            value={formData.message}
            onChange={handleChange}
            disabled={loading}
            required
          ></textarea>

          {error && (
            <p style={{ color: '#dc2626', fontSize: '0.9rem', margin: '0' }}>
              {error}
            </p>
          )}

          <button type="submit" disabled={loading}>
            {loading ? 'Sending...' : 'Send Message'}
          </button>
        </form>
      )}
    </section>
  );
}