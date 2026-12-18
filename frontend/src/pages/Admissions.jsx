import { useState } from 'react';
import { useEffect } from 'react';
import { useSchool } from '../school/SchoolContext';
import { apiFetch } from '../api/client';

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
  const school = useSchool();
  useEffect(() => { document.title = `Admissions | ${school.name}`; }, [school.name]);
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
      await apiFetch('/applications/', {
        method: 'POST',
        body: formData,
        auth: false,
      });
      setSubmitted(true);
      setFormData(INITIAL_FORM);
    } catch (err) {
      const firstFieldError = err.data?.errors ? Object.entries(err.data.errors)[0] : null;
      setError(firstFieldError
        ? `${firstFieldError[0]}: ${firstFieldError[1][0]}`
        : err.data?.message || 'Cannot connect to server.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="page">
      <div className="contact-header">
        <h1>Student Admissions</h1>
        <p>
          Apply to join {school.name}. Complete the student and parent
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
            aria-label="Student full name"
            value={formData.student_full_name}
            onChange={handleChange}
            disabled={loading}
            required
          />

          <label htmlFor="admission-date-of-birth" style={{ fontSize: '0.9rem', fontWeight: 500 }}>
            Date of Birth
          </label>
          <input
            type="date"
            id="admission-date-of-birth"
            name="date_of_birth"
            value={formData.date_of_birth}
            onChange={handleChange}
            disabled={loading}
            required
          />

          <select
            name="grade_applying_for"
            aria-label="Grade applying for"
            value={formData.grade_applying_for}
            onChange={handleChange}
            disabled={loading}
            required
          >
            <option value="">Select Grade Applying For</option>
            <option value="PP1">PP1 (Pre-Primary 1)</option>
            <option value="PP2">PP2 (Pre-Primary 2)</option>
            <option value="GRADE_1">Grade 1</option>
            <option value="GRADE_2">Grade 2</option>
            <option value="GRADE_3">Grade 3</option>
            <option value="GRADE_4">Grade 4</option>
            <option value="GRADE_5">Grade 5</option>
            <option value="GRADE_6">Grade 6</option>
            <option value="GRADE_7">Grade 7 (Junior Secondary)</option>
            <option value="GRADE_8">Grade 8 (Junior Secondary)</option>
            <option value="GRADE_9">Grade 9 (Junior Secondary)</option>
          </select>

          <input
            type="text"
            name="previous_school"
            placeholder="Previous School (Optional)"
            aria-label="Previous school"
            value={formData.previous_school}
            onChange={handleChange}
            disabled={loading}
          />

          <h3>Parent / Guardian Details</h3>

          <input
            type="text"
            name="parent_full_name"
            placeholder="Parent / Guardian Full Name"
            aria-label="Parent or guardian full name"
            value={formData.parent_full_name}
            onChange={handleChange}
            disabled={loading}
            required
          />

          <input
            type="email"
            name="parent_email"
            placeholder="Parent / Guardian Email"
            aria-label="Parent or guardian email"
            value={formData.parent_email}
            onChange={handleChange}
            disabled={loading}
            required
          />

          <input
            type="tel"
            name="parent_phone"
            placeholder="Parent / Guardian Phone (e.g. +254700000000)"
            aria-label="Parent or guardian phone"
            value={formData.parent_phone}
            onChange={handleChange}
            disabled={loading}
            required
          />

          <textarea
            rows="4"
            name="notes"
            placeholder="Additional Notes or Special Needs (Optional)"
            aria-label="Additional notes"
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