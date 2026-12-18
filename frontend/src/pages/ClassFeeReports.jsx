import { useEffect, useState } from 'react';
import { apiFetch } from '../api/client';
import { useSchool } from '../school/SchoolContext';
import {
  FinanceLayout,
  StatusBadge,
  errorMessage,
  formatMoney,
} from '../finance/FinanceCommon';
import {
  ClassReportFilters,
  ClassReportHeader,
  printReport,
  saveBlob,
} from './ClassReportingCommon';

export default function ClassFeeReports() {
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
      setData(await apiFetch(`/admin/class-fees/?${queryString()}`));
    } catch (err) {
      setError(errorMessage(err, 'Could not load the class fee report.'));
    } finally {
      setLoading(false);
    }
  }

  async function downloadPdf() {
    setDownloading(true);
    setError('');
    try {
      const blob = await apiFetch(
        `/admin/class-fees/pdf/?${queryString()}`,
        { responseType: 'blob' }
      );
      saveBlob(
        blob,
        `class-fee-report-${filters.academic_year}-${filters.term}-${filters.grade_level}-${filters.stream}.pdf`
      );
    } catch (err) {
      setError(errorMessage(err, 'Could not download the class fee report.'));
    } finally {
      setDownloading(false);
    }
  }

  return (
    <FinanceLayout
      title="Class fee report"
      subtitle="Class-specific invoice, payment and outstanding balance summary."
    >
      <ClassReportFilters
        filters={filters}
        onChange={setFilters}
        onSubmit={load}
        includeTerm
        submitLabel={loading ? 'Loading...' : 'Load class fees'}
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
              Print fee report
            </button>
          </div>

          <div className="class-report-printable">
            <ClassReportHeader data={data} title="Class Fee Report" />
            <div className="class-report-summary">
              <div className="finance-card">
                <span>Total invoiced</span>
                <strong>{formatMoney(data.summary.total_invoiced)}</strong>
              </div>
              <div className="finance-card">
                <span>Confirmed payments</span>
                <strong>{formatMoney(data.summary.total_confirmed_payments)}</strong>
              </div>
              <div className="finance-card">
                <span>Outstanding balance</span>
                <strong>{formatMoney(data.summary.total_outstanding)}</strong>
              </div>
              <div className="finance-card">
                <span>Fully paid</span>
                <strong>{data.summary.fully_paid_count}</strong>
              </div>
              <div className="finance-card">
                <span>Partial payments</span>
                <strong>{data.summary.partial_payment_count}</strong>
              </div>
              <div className="finance-card">
                <span>Unpaid balances</span>
                <strong>{data.summary.unpaid_balance_count}</strong>
              </div>
            </div>

            {data.learners.length === 0 ? (
              <div className="finance-empty">No active learners found.</div>
            ) : (
              <div className="table-scroll">
                <table className="class-report-table">
                  <thead>
                    <tr>
                      <th>Admission</th>
                      <th>Learner</th>
                      <th>Invoiced</th>
                      <th>Confirmed paid</th>
                      <th>Outstanding</th>
                      <th>Status</th>
                      <th>Adjustments</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.learners.map((learner) => (
                      <tr key={learner.id}>
                        <td>{learner.admission_number}</td>
                        <td>{learner.full_name}</td>
                        <td>{formatMoney(learner.total_invoiced)}</td>
                        <td>{formatMoney(learner.confirmed_paid)}</td>
                        <td>{formatMoney(learner.outstanding_balance)}</td>
                        <td><StatusBadge status={learner.invoice_status} /></td>
                        <td>
                          {learner.adjustments.length === 0
                            ? 'None'
                            : learner.adjustments.map((item) =>
                              `${item.type}: ${item.description} (${formatMoney(item.amount)})`
                            ).join('; ')}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </FinanceLayout>
  );
}
