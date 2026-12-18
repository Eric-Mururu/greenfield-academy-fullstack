
import { useEffect, useState } from 'react';
import { apiFetch } from '../api/client';
import { useSchool } from '../school/SchoolContext';
import {
  ReceiptPrint,
  StatusBadge,
  formatMoney,
} from '../finance/FinanceCommon';

export default function ParentDashboard() {
  const school = useSchool();
  const [children, setChildren] = useState([]);
  const [selected, setSelected] = useState('');
  const [dashboard, setDashboard] = useState(null);
  const [error, setError] = useState('');
  const [downloading, setDownloading] = useState(false);
  const [finance, setFinance] = useState(null);
  const [selectedPayment, setSelectedPayment] = useState(null);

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

  useEffect(() => {
    if (!selected) return;
    setFinance(null);
    apiFetch(`/fees/statement/${selected}/`)
      .then(setFinance)
      .catch((err) =>
        setError(err.data?.message || 'Could not load the finance statement.')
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
      const params = new URLSearchParams({
        academic_year: String(academicYear),
        term: String(term),
      });

      const blob = await apiFetch(
        `/reports/${selected}/pdf/?${params.toString()}`,
        { responseType: 'blob' }
      );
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

  function printReceipt(payment) {
    setSelectedPayment(payment);
    setTimeout(() => window.print(), 0);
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

          {finance && (
            <section className="finance-panel">
              <h2>Finance summary</h2>
              <div className="finance-grid">
                <div className="finance-card">
                  <span>Total invoiced</span>
                  <strong>{formatMoney(finance.total_invoiced)}</strong>
                </div>
                <div className="finance-card">
                  <span>Confirmed payments</span>
                  <strong>{formatMoney(finance.total_paid)}</strong>
                </div>
                <div className="finance-card">
                  <span>Outstanding balance</span>
                  <strong>{formatMoney(finance.total_outstanding)}</strong>
                </div>
              </div>

              <h3>Invoices</h3>
              {finance.invoices.length === 0 ? (
                <div className="finance-empty">No invoices are available.</div>
              ) : (
                <div className="finance-list">
                  {finance.invoices.map((invoice) => (
                    <article className="finance-item" key={invoice.id}>
                      <div className="finance-item-head">
                        <div>
                          <h3>{invoice.number}</h3>
                          <p>
                            {invoice.academic_year} · {invoice.term}
                          </p>
                        </div>
                        <StatusBadge status={invoice.status} />
                      </div>
                      <p>
                        <strong>Total:</strong> {formatMoney(invoice.total)}
                        {' · '}<strong>Paid:</strong> {formatMoney(invoice.paid)}
                        {' · '}<strong>Balance:</strong> {formatMoney(invoice.balance)}
                      </p>
                      <p>
                        <strong>Additional charges:</strong>{' '}
                        {formatMoney(invoice.additional_charges)}
                        {' · '}<strong>Credits:</strong>{' '}
                        {formatMoney(invoice.credits)}
                      </p>
                      <div className="table-scroll">
                        <table className="finance-table">
                          <thead>
                            <tr><th>Fee item</th><th>Amount</th><th>Paid</th><th>Balance</th></tr>
                          </thead>
                          <tbody>
                            {invoice.items.map((item) => (
                              <tr key={item.id}>
                                <td>{item.name}</td>
                                <td>{formatMoney(item.amount)}</td>
                                <td>{formatMoney(item.paid)}</td>
                                <td>{formatMoney(item.balance)}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                      {invoice.adjustments.length > 0 && (
                        <div>
                          <strong>Adjustments</strong>
                          <ul>
                            {invoice.adjustments.map((adjustment) => (
                              <li key={adjustment.id}>
                                {adjustment.description} · {adjustment.type} ·{' '}
                                {formatMoney(adjustment.amount)} · {adjustment.reason}
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </article>
                  ))}
                </div>
              )}

              <h3>Payment history</h3>
              {finance.payments.length === 0 ? (
                <div className="finance-empty">No payments have been recorded.</div>
              ) : (
                <div className="table-scroll">
                  <table className="finance-table">
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th>Amount</th>
                        <th>Method</th>
                        <th>Status</th>
                        <th>Receipt</th>
                        <th>Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {finance.payments.map((payment) => (
                        <tr key={payment.id}>
                          <td>{payment.transaction_date || payment.created_at}</td>
                          <td>{formatMoney(payment.amount)}</td>
                          <td>{payment.method}</td>
                          <td><StatusBadge status={payment.status} /></td>
                          <td>{payment.receipt || 'Not available'}</td>
                          <td>
                            <button
                              type="button"
                              className="btn btn-outline"
                              disabled={
                                payment.status !== 'confirmed' || !payment.receipt
                              }
                              onClick={() => printReceipt(payment)}
                            >
                              View / print
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          )}
        </>
      )}

      <ReceiptPrint
        payment={selectedPayment}
        learner={finance?.learner}
        schoolName={school.name}
      />
    </section>
  );
}
