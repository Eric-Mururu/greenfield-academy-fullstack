import { useState } from 'react';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api';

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
      const response = await fetch(`${API_BASE}/contact/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(formData),
      });

      const data = await response.json();

      if (response.ok) {
        setSubmitted(true);
        setFormData(INITIAL_FORM);
      } else {
        // Grab the first validation error from Django if available
        const firstFieldError = data?.errors
          ? Object.values(data.errors)[0]?.[0]
          : null;
        setError(firstFieldError || data.message || 'Please check your form fields.');
      }
    } catch {
      setError('Cannot connect to server. Check that Django is running.');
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
            value={formData.full_name}
            onChange={handleChange}
            disabled={loading}
            required
          />
          <input
            type="email"
            name="email"
            placeholder="Email Address"
            value={formData.email}
            onChange={handleChange}
            disabled={loading}
            required
          />
          <input
            type="tel"
            name="phone"
            placeholder="Phone Number (Optional)"
            value={formData.phone}
            onChange={handleChange}
            disabled={loading}
          />
          <input
            type="text"
            name="subject"
            placeholder="Subject"
            value={formData.subject}
            onChange={handleChange}
            disabled={loading}
            required
          />
          <textarea
            rows="4"
            name="message"
            placeholder="Your Message"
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