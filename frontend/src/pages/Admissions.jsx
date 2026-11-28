import { useState } from 'react';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api';

const INITIAL_FORM = {
  student_full_name: '',
  date_of_birth: '',
  grade_applying_for: '',
  previous_school: '',
  parent_full_name: '',
  parent_email: '',
  parent_phone: '',
  notes: '',
};

export default function Admissions() {
  const [formData, setFormData] = useState(INITIAL_FORM);
  const [loading, setLoading] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState('');

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const response = await fetch(`${API_BASE}/applications/`, {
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
        const firstFieldError = data?.errors
          ? Object.entries(data.errors)[0]
          : null;
        if (firstFieldError) {
          const [field, messages] = firstFieldError;
          setError(`${field}: ${messages[0]}`);
        } else {
          setError(data.message || 'Please check the application fields.');
        }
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
        <h1>Student Admissions</h1>
        <p>
          Apply to join Greenfield Academy. Complete the student and parent
          details below and our admissions team will review your application.
        </p>
      </div>

      {submitted ? (
        <div className="success-msg">
          <p>
            Thank you! Your admission application has been submitted and is now
            under review.
          </p>
         <button
  className="btn btn-gold"
  type="button"
  onClick={() => setSubmitted(false)}
>
  Submit Another Application
</button>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="contact-form">
          <h3>Student Details</h3>

          <input
            type="text"
            name="student_full_name"
            placeholder="Student Full Name"
            value={formData.student_full_name}
            onChange={handleChange}
            disabled={loading}
            required
          />

          <label style={{ fontSize: '0.9rem', fontWeight: 500 }}>
            Date of Birth
          </label>
          <input
            type="date"
            name="date_of_birth"
            value={formData.date_of_birth}
            onChange={handleChange}
            disabled={loading}
            required
          />

          <select
            name="grade_applying_for"
            value={formData.grade_applying_for}
            onChange={handleChange}
            disabled={loading}
            required
          >
            <option value="">Select Grade Applying For</option>
            <option value="PP1">PP1 (Pre-Primary 1)</option>
            <option value="PP2">PP2 (Pre-Primary 2)</option>
            <option value="Grade 1">Grade 1</option>
            <option value="Grade 2">Grade 2</option>
            <option value="Grade 3">Grade 3</option>
            <option value="Grade 4">Grade 4</option>
            <option value="Grade 5">Grade 5</option>
            <option value="Grade 6">Grade 6</option>
            <option value="Grade 7">Grade 7 (Junior Secondary)</option>
            <option value="Grade 8">Grade 8 (Junior Secondary)</option>
            <option value="Grade 9">Grade 9 (Junior Secondary)</option>
          </select>

          <input
            type="text"
            name="previous_school"
            placeholder="Previous School (Optional)"
            value={formData.previous_school}
            onChange={handleChange}
            disabled={loading}
          />

          <h3>Parent / Guardian Details</h3>

          <input
            type="text"
            name="parent_full_name"
            placeholder="Parent / Guardian Full Name"
            value={formData.parent_full_name}
            onChange={handleChange}
            disabled={loading}
            required
          />

          <input
            type="email"
            name="parent_email"
            placeholder="Parent / Guardian Email"
            value={formData.parent_email}
            onChange={handleChange}
            disabled={loading}
            required
          />

          <input
            type="tel"
            name="parent_phone"
            placeholder="Parent / Guardian Phone (e.g. +254700000000)"
            value={formData.parent_phone}
            onChange={handleChange}
            disabled={loading}
            required
          />

          <textarea
            rows="4"
            name="notes"
            placeholder="Additional Notes or Special Needs (Optional)"
            value={formData.notes}
            onChange={handleChange}
            disabled={loading}
          ></textarea>

          {error && (
            <p style={{ color: '#dc2626', fontSize: '0.9rem', margin: '0' }}>
              {error}
            </p>
          )}

          <button type="submit" disabled={loading}>
            {loading ? 'Submitting Application...' : 'Submit Application'}
          </button>
        </form>
      )}
    </section>
  );
}