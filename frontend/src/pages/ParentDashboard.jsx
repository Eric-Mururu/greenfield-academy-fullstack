
import { useEffect, useState } from 'react';
import { apiFetch, API_BASE } from '../api/client';

export default function ParentDashboard() {
  const [children, setChildren] = useState([]);
  const [selected, setSelected] = useState('');
  const [dashboard, setDashboard] = useState(null);
  const [error, setError] = useState('');
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    apiFetch('/parent/children/')
      .then((data) => {
        setChildren(data.children);
        if (data.children[0]) {
          setSelected(String(data.children[0].id));
        }
      })
      .catch((err) =>
        setError(err.data?.message || 'Could not load children.')
      );
  }, []);

  useEffect(() => {
    if (!selected) return;

    setDashboard(null);
    setError('');

    apiFetch(`/parent/children/${selected}/dashboard/`)
      .then(setDashboard)
      .catch((err) =>
        setError(err.data?.message || 'Could not load dashboard.')
      );
  }, [selected]);

  const academicYear = dashboard?.selected_period?.academic_year;
  const term = dashboard?.selected_period?.term;

  const reportAvailable =
    academicYear != null &&
    academicYear !== '' &&
    term != null &&
    term !== '';

  async function downloadReport() {
    if (!selected || !reportAvailable) return;

    setDownloading(true);
    setError('');

    try {
      const token = localStorage.getItem('school_token');

      if (!token) {
        window.location.assign('/login');
        return;
      }

      const params = new URLSearchParams({
        academic_year: String(academicYear),
        term: String(term),
      });

      const response = await fetch(
        `${API_BASE}/reports/${selected}/pdf/?${params.toString()}`,
        {
          method: 'GET',
          headers: {
            Authorization: `Token ${token}`,
          },
        }
      );

      if (response.status === 401) {
        localStorage.removeItem('school_token');
        window.location.assign('/login');
        return;
      }

      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(
          data.detail ||
          data.message ||
          'Could not download the student report.'
        );
      }

      const blob = await response.blob();
      const fileUrl = window.URL.createObjectURL(blob);

      const link = document.createElement('a');
      link.href = fileUrl;
      link.download = `student-report-${selected}.pdf`;

      document.body.appendChild(link);
      link.click();
      link.remove();

      window.URL.revokeObjectURL(fileUrl);

    } catch (err) {
      setError(err.message || 'PDF download failed. Please try again.');
    } finally {
      setDownloading(false);
    }
  }

  return (
    <section className="page">
      <h1>Your children</h1>

      {error && <p className="form-error">{error}</p>}

      {children.length > 1 && (
        <label>
          Child
          <select
            value={selected}
            onChange={(e) => setSelected(e.target.value)}
          >
            {children.map((child) => (
              <option key={child.id} value={child.id}>
                {child.full_name} - {child.admission_number}
              </option>
            ))}
          </select>
        </label>
      )}

      {dashboard && (
        <>
          <h2>{dashboard.student.full_name}</h2>

          <p>
            <strong>Admission number:</strong>{' '}
            {dashboard.student.admission_number || 'Not available'}
          </p>

          {dashboard.results.length > 0 ? (
            <div className="table-scroll">
              <table className="results-table">
                <thead>
                  <tr>
                    <th>Learning area</th>
                    <th>Total</th>
                    <th>Rubric</th>
                  </tr>
                </thead>

                <tbody>
                  {dashboard.results.map((row) => (
                    <tr key={row.id}>
                      <td>{row.learning_area_name}</td>
                      <td>{row.total_score}</td>
                      <td>{row.rubric_level}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p>No published results for the selected period.</p>
          )}

          {reportAvailable ? (
            <button
              className="btn btn-primary"
              type="button"
              onClick={downloadReport}
              disabled={downloading}
            >
              {downloading ? 'Preparing PDF...' : 'Download PDF'}
            </button>
          ) : (
            <p>
              A report is not available for download because
              no reporting period has been published yet.
            </p>
          )}
        </>
      )}
    </section>
  );
}
