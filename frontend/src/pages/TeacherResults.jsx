
import { useEffect, useState } from 'react';
import { useParams, useSearchParams } from 'react-router-dom';
import { apiFetch } from '../api/client';
import { useSchool } from '../school/SchoolContext';

function rubric(total) {
  if (total >= 80) return 'EE';
  if (total >= 65) return 'ME';
  if (total >= 50) return 'AE';
  if (total !== null && total !== undefined) return 'BE';
  return '';
}

function isValidScoreInput(value) {
  if (value === '') return true;

  // Allow a decimal point while the teacher is still typing.
  if (!/^\d{0,3}(\.\d{0,2})?$/.test(value)) return false;

  const number = Number(value);

  return Number.isFinite(number) && number >= 0 && number <= 100;
}

export default function TeacherResults() {
  const { learningAreaId, stream } = useParams();
  const [searchParams] = useSearchParams();
  const school = useSchool();
  const year = Number(searchParams.get('academic_year') || school.current_academic_year);
  const term = searchParams.get('term') || school.current_term;

  const [sheet, setSheet] = useState(null);
  const [draft, setDraft] = useState({});
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [saving, setSaving] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [rowErrors, setRowErrors] = useState({});

  useEffect(() => {
    apiFetch(`/teacher/results/?learning_area=${learningAreaId}&stream=${encodeURIComponent(stream)}&academic_year=${year}&term=${term}`)
      .then((data) => {
        setSheet(data);

        const next = {};
        data.students.forEach((row) => {
          next[row.student_id] = {
            formative_score: row.formative_score ?? '',
            summative_score: row.summative_score ?? '',
            facilitator_remark: row.facilitator_remark || '',
          };
        });

        setDraft(next);
        setDirty(false);
      })
      .catch((err) => setError(err.data?.message || 'Could not load results.'));
  }, [learningAreaId, stream, year, term]);

  useEffect(() => {
    function warn(event) {
      if (!dirty) return;
      event.preventDefault();
      event.returnValue = '';
    }

    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [dirty]);

  function update(studentId, field, value) {
    setDirty(true);
    setError('');
    setSuccess('');
    setRowErrors((current) => ({ ...current, [studentId]: '' }));

    setDraft((current) => ({
      ...current,
      [studentId]: {
        ...current[studentId],
        [field]: value,
      },
    }));
  }

  function updateScore(studentId, field, value) {
    if (!isValidScoreInput(value)) {
      setError('Scores must be between 0 and 100, with a maximum of two decimal places.');
      return;
    }

    update(studentId, field, value);
  }

  async function save() {
    const rows = Object.entries(draft);

    for (const [studentId, row] of rows) {
      const formative = row.formative_score;
      const summative = row.summative_score;

      if ((formative === '') !== (summative === '')) {
        setError('Each learner must have both scores or both empty.');
        return;
      }

      if (formative === '' && summative === '') continue;

      const formativeNumber = Number(formative);
      const summativeNumber = Number(summative);

      if (
        !Number.isFinite(formativeNumber) ||
        !Number.isFinite(summativeNumber) ||
        formativeNumber < 0 ||
        formativeNumber > 100 ||
        summativeNumber < 0 ||
        summativeNumber > 100
      ) {
        setError(`Invalid score for learner ID ${studentId}. Scores must be between 0 and 100.`);
        return;
      }

      if (
        !/^\d+(\.\d{1,2})?$/.test(String(formative)) ||
        !/^\d+(\.\d{1,2})?$/.test(String(summative))
      ) {
        setError('Scores can have a maximum of two decimal places.');
        return;
      }
    }

    setSaving(true);
    setError('');
    setSuccess('');
    setRowErrors({});

    try {
      const data = await apiFetch('/teacher/results/', {
        method: 'POST',
        body: {
          learning_area: Number(learningAreaId),
          stream,
          academic_year: year,
          term,
          results: rows.map(([studentId, row]) => ({
            student_id: Number(studentId),
            formative_score: row.formative_score === '' ? null : Number(row.formative_score),
            summative_score: row.summative_score === '' ? null : Number(row.summative_score),
            facilitator_remark: row.facilitator_remark,
          })),
        },
      });

      setSheet(data);
      setDirty(false);
      setSuccess(data.message);
    } catch (err) {
      const resultErrors = err.data?.errors?.results;
      if (Array.isArray(resultErrors)) {
        const mapped = {};
        resultErrors.forEach((rowError, index) => {
          const studentId = rows[index]?.[0];
          if (studentId && rowError) {
            mapped[studentId] = Object.values(rowError)
              .flat()
              .join(' ');
          }
        });
        setRowErrors(mapped);
      }
      setError(err.data?.message || 'Could not save results. Please check the scores.');
    } finally {
      setSaving(false);
    }
  }

  function moveCell(event) {
    if (!['ArrowRight', 'ArrowLeft', 'Enter'].includes(event.key)) return;

    event.preventDefault();

    const inputs = Array.from(
      event.currentTarget.closest('tbody').querySelectorAll('input')
    );

    const index = inputs.indexOf(event.currentTarget);
    const offset = event.key === 'ArrowLeft' ? -1 : 1;

    inputs[index + offset]?.focus();
  }

  if (!sheet) {
    return (
      <section className="page">
        <p>{error || 'Loading...'}</p>
      </section>
    );
  }

  return (
    <section className="page">
      <h1>{sheet.learning_area.name} - {sheet.stream}</h1>

      {error && <p className="form-error">{error}</p>}
      {success && <p className="success-msg">{success}</p>}

      <div className="table-scroll">
        <table className="results-table">
          <thead>
            <tr>
              <th>Admission</th>
              <th>Name</th>
              <th>Formative</th>
              <th>Summative</th>
              <th>Total</th>
              <th>Rubric</th>
              <th>Remark</th>
            </tr>
          </thead>

          <tbody>
            {sheet.students.map((row) => {
              const values = draft[row.student_id] || {};

              const formative =
                values.formative_score === '' ? null : Number(values.formative_score);

              const summative =
                values.summative_score === '' ? null : Number(values.summative_score);

              const total =
                formative !== null && summative !== null
                  ? (formative + summative) / 2
                  : null;

              return (
                <tr key={row.student_id}>
                  <td>{row.admission_number}</td>
                  <td>{row.full_name}</td>

                  <td>
                    <input
                      type="number"
                      min="0"
                      max="100"
                      step="0.01"
                      value={values.formative_score ?? ''}
                      onChange={(e) =>
                        updateScore(row.student_id, 'formative_score', e.target.value)
                      }
                      onKeyDown={moveCell}
                    />
                  </td>

                  <td>
                    <input
                      type="number"
                      min="0"
                      max="100"
                      step="0.01"
                      value={values.summative_score ?? ''}
                      onChange={(e) =>
                        updateScore(row.student_id, 'summative_score', e.target.value)
                      }
                      onKeyDown={moveCell}
                    />
                  </td>

                  <td>{total === null ? '-' : total.toFixed(2)}</td>
                  <td>{rubric(total)}</td>

                  <td>
                    <input
                      value={values.facilitator_remark ?? ''}
                      maxLength={500}
                      onChange={(e) =>
                        update(row.student_id, 'facilitator_remark', e.target.value)
                      }
                    />
                    {rowErrors[row.student_id] && (
                      <span className="form-error">
                        {rowErrors[row.student_id]}
                      </span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <button
        className="btn btn-primary"
        type="button"
        onClick={save}
        disabled={saving}
      >
        {saving ? 'Saving...' : 'Save all'}
      </button>
    </section>
  );
}
