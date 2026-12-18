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

export default function ClassLists() {
  const school = useSchool();
  const [filters, setFilters] = useState({
    academic_year: school.current_academic_year || 2027,
    grade_level: 'GRADE_7',
    stream: 'East',
  });
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    setFilters((current) => ({
      ...current,
      academic_year: school.current_academic_year || current.academic_year,
    }));
  }, [school.current_academic_year]);

  async function load(event) {
    event.preventDefault();
    setLoading(true);
    setError('');
    setData(null);
    try {
      const params = new URLSearchParams({
        academic_year: String(filters.academic_year),
        grade_level: filters.grade_level,
        stream: filters.stream,
      });
      setData(await apiFetch(`/admin/class-lists/?${params.toString()}`));
    } catch (err) {
      setError(errorMessage(err, 'Could not load the class list.'));
    } finally {
      setLoading(false);
    }
  }

  async function downloadPdf() {
    setDownloading(true);
    setError('');
    try {
      const params = new URLSearchParams({
        academic_year: String(filters.academic_year),
        grade_level: filters.grade_level,
        stream: filters.stream,
      });
      const blob = await apiFetch(
        `/admin/class-lists/pdf/?${params.toString()}`,
        { responseType: 'blob' }
      );
      saveBlob(
        blob,
        `class-list-${filters.academic_year}-${filters.grade_level}-${filters.stream}.pdf`
      );
    } catch (err) {
      setError(errorMessage(err, 'Could not download the class list.'));
    } finally {
      setDownloading(false);
    }
  }

  return (
    <section className="page class-report-page">
      <h1>Class lists</h1>
      <p>Generate a printable list of active learners in a selected class.</p>
      <ClassReportFilters
        filters={filters}
        onChange={setFilters}
        onSubmit={load}
        submitLabel={loading ? 'Loading...' : 'Load class list'}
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
              {downloading ? 'Preparing PDF...' : 'Download PDF'}
            </button>
            <button
              type="button"
              className="btn btn-outline"
              onClick={printReport}
            >
              Print class list
            </button>
          </div>

          <div className="class-report-printable">
            <ClassReportHeader data={data} title="Active Learner Class List" />
            {data.learners.length === 0 ? (
              <div className="finance-empty">No active learners found.</div>
            ) : (
              <div className="table-scroll">
                <table className="class-report-table">
                  <thead>
                    <tr>
                      <th>Admission number</th>
                      <th>Learner name</th>
                      <th>UPI</th>
                      <th>Guardian</th>
                      <th>Guardian phone</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.learners.map((learner) => (
                      <tr key={learner.id}>
                        <td>{learner.admission_number}</td>
                        <td>{learner.full_name}</td>
                        <td>{learner.upi_number || 'Not available'}</td>
                        <td>{learner.guardian_name || 'Not available'}</td>
                        <td>{learner.guardian_phone || 'Not available'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </section>
  );
}
