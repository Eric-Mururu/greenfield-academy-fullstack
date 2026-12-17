import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { apiFetch } from '../api/client';
import { useSchool } from '../school/SchoolContext';

export default function TeacherHome() {
  const school = useSchool();
  const [year, setYear] = useState(school.current_academic_year);
  const [term, setTerm] = useState(school.current_term);
  const [data, setData] = useState({ subject_assignments: [], class_assignments: [] });
  const [error, setError] = useState('');

  useEffect(() => {
    apiFetch(`/teacher/assignments/?academic_year=${year}`)
      .then(setData)
      .catch((err) => setError(err.data?.message || 'Could not load assignments.'));
  }, [year]);

  return (
    <section className="page">
      <h1>Teacher dashboard</h1>
      {error && <p className="form-error">{error}</p>}
      <div className="toolbar">
        <label>Academic year
          <input type="number" value={year} onChange={(e) => setYear(Number(e.target.value))} />
        </label>
        <label>Term
          <select value={term} onChange={(e) => setTerm(e.target.value)}>
            <option value="TERM_1">Term 1</option>
            <option value="TERM_2">Term 2</option>
            <option value="TERM_3">Term 3</option>
          </select>
        </label>
      </div>
      <h2>Learning areas</h2>
      <div className="assignment-grid">
        {data.subject_assignments.map((item) => (
          <Link
            className="assignment-card"
            key={`${item.learning_area_id}-${item.stream}`}
            to={`/teacher/results/${item.learning_area_id}/${encodeURIComponent(item.stream)}?academic_year=${year}&term=${term}`}
          >
            <strong>{item.learning_area_name}</strong>
            <span>{item.grade_display} - {item.stream}</span>
          </Link>
        ))}
      </div>
      <h2>My classes</h2>
      {data.class_assignments.map((item) => (
        <Link
          className="assignment-card"
          key={`${item.grade_level}-${item.stream}`}
          to={`/teacher/class/${item.grade_level}/${encodeURIComponent(item.stream)}`}
        >
          {item.grade_display} - {item.stream}
        </Link>
      ))}
    </section>
  );
}
