
import { useEffect, useState } from 'react';
import { apiFetch } from '../api/client';
import { useSchool } from '../school/SchoolContext';

export default function AdminHome() {
  const school = useSchool();

  const [grade, setGrade] = useState('GRADE_7');
  const [stream, setStream] = useState('East');
  const [year, setYear] = useState(school.current_academic_year);
  const [term, setTerm] = useState(school.current_term);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [missingResults, setMissingResults] = useState([]);

  async function publish() {
    setError('');
    setMessage('');
    setMissingResults([]);

    try {
      const data = await apiFetch('/admin/publish-results/', {
        method: 'POST',
        body: {
          grade_level: grade,
          stream,
          academic_year: year,
          term,
          is_published: true,
        },
      });

      setMessage(data.message);
    } catch (err) {
      setError(err.data?.message || 'Could not publish.');

      const missing = err.data?.errors?.missing_results;

      if (Array.isArray(missing)) {
        setMissingResults(missing);
      }
    }
  }

  useEffect(() => {
    setYear(school.current_academic_year);
    setTerm(school.current_term);
  }, [school.current_academic_year, school.current_term]);

  return (
    <section className="page">
      <h1>Administrator dashboard</h1>

      <p>
        <a href={import.meta.env.VITE_ADMIN_URL || '/admin/'}>
          Open Django admin
        </a>
      </p>

      <h2>Publish results</h2>

      <div className="toolbar">
        <input
          value={grade}
          onChange={(e) => setGrade(e.target.value)}
          aria-label="Grade level"
        />

        <input
          value={stream}
          onChange={(e) => setStream(e.target.value)}
          aria-label="Stream"
        />

        <input
          type="number"
          value={year}
          onChange={(e) => setYear(Number(e.target.value))}
          aria-label="Academic year"
        />

        <select
          value={term}
          onChange={(e) => setTerm(e.target.value)}
          aria-label="Term"
        >
          <option value="TERM_1">Term 1</option>
          <option value="TERM_2">Term 2</option>
          <option value="TERM_3">Term 3</option>
        </select>
      </div>

      {error && <p className="form-error">{error}</p>}

      {missingResults.length > 0 && (
        <div className="missing-results">
          <h3>Missing assessment results</h3>

          <p>
            {missingResults.length} result entries are missing.
            Complete these before publishing.
          </p>

          <ul>
            {missingResults.map((item, index) => (
              <li key={`${item.student_id}-${item.learning_area}-${index}`}>
                <strong>{item.admission_number}</strong>
                {' — '}
                {item.learning_area}
              </li>
            ))}
          </ul>
        </div>
      )}

      {message && <p className="success-msg">{message}</p>}

      <button
        className="btn btn-primary"
        type="button"
        onClick={publish}
      >
        Publish class results
      </button>
    </section>
  );
}
