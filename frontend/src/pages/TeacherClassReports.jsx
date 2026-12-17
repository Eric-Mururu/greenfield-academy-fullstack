import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { apiFetch } from '../api/client';
import { useSchool } from '../school/SchoolContext';

export default function TeacherClassReports() {
  const { gradeLevel, stream } = useParams();
  const school = useSchool();
  const [year, setYear] = useState(school.current_academic_year);
  const [term, setTerm] = useState(school.current_term);
  const [draft, setDraft] = useState({});
  const [sheet, setSheet] = useState(null);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    apiFetch(`/teacher/class-reports/?grade_level=${gradeLevel}&stream=${encodeURIComponent(stream)}&academic_year=${year}&term=${term}`)
      .then((data) => {
        setSheet(data);
        const next = {};
        data.students.forEach((row) => { next[row.student_id] = row; });
        setDraft(next);
      })
      .catch((err) => setError(err.data?.message || 'Could not load class reports.'));
  }, [gradeLevel, stream, year, term]);

  function update(id, field, value) {
    setDraft((current) => ({
      ...current,
      [id]: { ...current[id], [field]: value },
    }));
  }

  async function save() {
    setError('');
    setSuccess('');
    try {
      await apiFetch('/teacher/class-reports/', {
        method: 'PUT',
        body: {
          grade_level: gradeLevel,
          stream,
          academic_year: year,
          term,
          reports: Object.values(draft).map((row) => ({
            student_id: row.student_id,
            days_present: Number(row.days_present),
            total_days: Number(row.total_days),
            core_competencies_notes: row.core_competencies_notes,
            co_curricular_notes: row.co_curricular_notes,
            class_teacher_remark: row.class_teacher_remark,
          })),
        },
      });
      setSuccess('Class reports saved.');
    } catch (err) {
      setError(err.data?.message || 'Could not save class reports.');
    }
  }

  return (
    <section className="page">
      <h1>Class reports - {gradeLevel} {stream}</h1>
      <div className="toolbar">
        <input type="number" value={year} onChange={(e) => setYear(Number(e.target.value))} aria-label="Academic year" />
        <select value={term} onChange={(e) => setTerm(e.target.value)} aria-label="Term">
          <option value="TERM_1">Term 1</option>
          <option value="TERM_2">Term 2</option>
          <option value="TERM_3">Term 3</option>
        </select>
      </div>
      {error && <p className="form-error">{error}</p>}
      {success && <p className="success-msg">{success}</p>}
      {sheet && (
        <div className="table-scroll">
          <table className="results-table">
            <thead><tr><th>Admission</th><th>Name</th><th>Present</th><th>Total</th><th>Core competencies</th><th>Co-curricular</th><th>Remark</th></tr></thead>
            <tbody>
              {sheet.students.map((row) => (
                <tr key={row.student_id}>
                  <td>{row.admission_number}</td>
                  <td>{row.full_name}</td>
                  <td><input type="number" min="0" value={draft[row.student_id]?.days_present ?? 0} onChange={(e) => update(row.student_id, 'days_present', e.target.value)} /></td>
                  <td><input type="number" min="0" value={draft[row.student_id]?.total_days ?? 0} onChange={(e) => update(row.student_id, 'total_days', e.target.value)} /></td>
                  <td><input value={draft[row.student_id]?.core_competencies_notes ?? ''} onChange={(e) => update(row.student_id, 'core_competencies_notes', e.target.value)} /></td>
                  <td><input value={draft[row.student_id]?.co_curricular_notes ?? ''} onChange={(e) => update(row.student_id, 'co_curricular_notes', e.target.value)} /></td>
                  <td><input value={draft[row.student_id]?.class_teacher_remark ?? ''} onChange={(e) => update(row.student_id, 'class_teacher_remark', e.target.value)} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <button className="btn btn-primary" type="button" onClick={save}>Save reports</button>
    </section>
  );
}
