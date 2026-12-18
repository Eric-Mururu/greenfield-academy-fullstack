import { useEffect, useState } from 'react';
import { apiFetch } from '../api/client';
import { useSchool } from '../school/SchoolContext';
import { errorMessage } from '../finance/FinanceCommon';
import {
  ClassReportFilters,
  ClassReportHeader,
  printReport,
  saveBlob,
} from './ClassReportingCommon';

export default function BulkReportForms() {
  const school = useSchool();
  const [filters, setFilters] = useState({
    academic_year: school.current_academic_year || 2027,
    grade_level: 'GRADE_7',
    stream: 'East',
    term: school.current_term || 'TERM_1',
  });
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    setFilters((current) => ({
      ...current,
      academic_year: school.current_academic_year || current.academic_year,
      term: school.current_term || current.term,
    }));
  }, [school.current_academic_year, school.current_term]);

  function queryString() {
    const params = new URLSearchParams({
      academic_year: String(filters.academic_year),
      grade_level: filters.grade_level,
      stream: filters.stream,
      term: filters.term,
    });
    return params.toString();
  }

  async function load(event) {
    event.preventDefault();
    setLoading(true);
    setError('');
    setData(null);
    try {
      setData(await apiFetch(`/admin/bulk-report-forms/?${queryString()}`));
    } catch (err) {
      setError(errorMessage(err, 'Could not load bulk report forms.'));
    } finally {
      setLoading(false);
    }
  }

  async function downloadPdf() {
    setDownloading(true);
    setError('');
    try {
      const blob = await apiFetch(
        `/admin/bulk-report-forms/pdf/?${queryString()}`,
        { responseType: 'blob' }
      );
      saveBlob(
        blob,
        `bulk-report-forms-${filters.academic_year}-${filters.term}-${filters.grade_level}-${filters.stream}.pdf`
      );
    } catch (err) {
      setError(errorMessage(err, 'Could not download bulk report forms.'));
    } finally {
      setDownloading(false);
    }
  }

  return (
    <section className="page class-report-page">
      <h1>Bulk report forms</h1>
      <p>Generate one PDF containing published report forms for every learner in a class.</p>
      <ClassReportFilters
        filters={filters}
        onChange={setFilters}
        onSubmit={load}
        includeTerm
        submitLabel={loading ? 'Loading...' : 'Load published reports'}
      />
      {error && <p className="form-error">{error}</p>}

      {data && (
        <>
          <div className="class-report-actions no-print">
            <button
              type="button"
              className="btn btn-navy"
              onClick={downloadPdf}
              disabled={downloading}
            >
              {downloading ? 'Preparing PDF...' : 'Download combined PDF'}
            </button>
            <button
              type="button"
              className="btn btn-outline"
              onClick={printReport}
            >
              Print report forms
            </button>
          </div>

          <div className="class-report-printable">
            <ClassReportHeader data={data} title="Published Class Report Forms" />
            {data.learners.length === 0 ? (
              <div className="finance-empty">No active learners found.</div>
            ) : data.learners.map((learner) => (
              <article className="class-report-learner" key={learner.id}>
                <h3>{learner.full_name}</h3>
                <p>
                  Admission: {learner.admission_number} ·
                  {' '}{learner.grade_display} · {learner.stream}
                </p>
                {learner.missing_learning_areas.length > 0 && (
                  <p className="class-report-missing">
                    Missing learning areas: {learner.missing_learning_areas.join(', ')}
                  </p>
                )}
                {learner.results.length === 0 ? (
                  <p>No assessment results are available for this published term.</p>
                ) : (
                  <div className="table-scroll">
                    <table className="class-report-table">
                      <thead>
                        <tr>
                          <th>Learning area</th>
                          <th>Formative</th>
                          <th>Summative</th>
                          <th>Total</th>
                          <th>Rubric</th>
                          <th>Remark</th>
                        </tr>
                      </thead>
                      <tbody>
                        {learner.results.map((result) => (
                          <tr key={result.learning_area_id}>
                            <td>{result.learning_area_name}</td>
                            <td>{result.formative_score}</td>
                            <td>{result.summative_score}</td>
                            <td>{result.total_score}</td>
                            <td>{result.rubric_level}</td>
                            <td>{result.facilitator_remark || 'Not available'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
                {learner.missing_term_report ? (
                  <p className="class-report-missing">Term report information is not available.</p>
                ) : (
                  <div>
                    <p>
                      Attendance: {learner.term_report.days_present}/{learner.term_report.total_days}
                    </p>
                    <p>
                      Core competencies:{' '}
                      {learner.term_report.core_competencies_notes || 'Not available'}
                    </p>
                    <p>
                      Co-curricular:{' '}
                      {learner.term_report.co_curricular_notes || 'Not available'}
                    </p>
                    <p>
                      Class teacher remark:{' '}
                      {learner.term_report.class_teacher_remark || 'Not available'}
                    </p>
                    <p>
                      Headteacher remark:{' '}
                      {learner.term_report.headteacher_remark || 'Not available'}
                    </p>
                  </div>
                )}
              </article>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
