import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { apiFetch } from '../api/client';
import {
  FinanceLayout,
  errorMessage,
  formatMoney,
} from '../finance/FinanceCommon';

export default function BursarDashboard() {
  const [structures, setStructures] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([
      apiFetch('/fees/structures/'),
      apiFetch('/fees/summary/'),
    ])
      .then(([structureData, summaryData]) => {
        setStructures(structureData);
        setSummary(summaryData);
      })
      .catch((err) =>
        setError(errorMessage(err, 'Could not load finance information.'))
      )
      .finally(() => setLoading(false));
  }, []);

  const activeStructures = structures.filter((item) => item.is_active).length;

  return (
    <FinanceLayout
      title="Bursar dashboard"
      subtitle="Finance operations and live fee-structure information."
    >
      {error && <p className="form-error">{error}</p>}

      <div className="finance-grid">
        <div className="finance-card">
          <span>Active fee structures</span>
          <strong>{loading ? '...' : activeStructures}</strong>
        </div>
        <div className="finance-card">
          <span>Total invoiced</span>
          <strong>{summary ? formatMoney(summary.total_invoiced) : '...'}</strong>
        </div>
        <div className="finance-card">
          <span>Confirmed payments</span>
          <strong>
            {summary ? formatMoney(summary.total_confirmed_payments) : '...'}
          </strong>
        </div>
        <div className="finance-card">
          <span>Outstanding fees</span>
          <strong>
            {summary ? formatMoney(summary.total_outstanding) : '...'}
          </strong>
        </div>
        <div className="finance-card">
          <span>Learners with outstanding fees</span>
          <strong>
            {summary ? summary.learners_with_outstanding : '...'}
          </strong>
        </div>
      </div>

      {summary && (
        <div className="finance-panel">
          <h2>Recent confirmed payments</h2>
          {summary.recent_transactions.length === 0 ? (
            <div className="finance-empty">No confirmed payments yet.</div>
          ) : (
            <div className="table-scroll">
              <table className="finance-table">
                <thead>
                  <tr>
                    <th>Payment date</th>
                    <th>Learner</th>
                    <th>Admission</th>
                    <th>Amount</th>
                    <th>Method</th>
                    <th>Receipt</th>
                  </tr>
                </thead>
                <tbody>
                  {summary.recent_transactions.map((payment) => (
                    <tr key={payment.id}>
                      <td>{payment.payment_date}</td>
                      <td>{payment.learner_name}</td>
                      <td>{payment.admission_number}</td>
                      <td>{formatMoney(payment.amount)}</td>
                      <td>{payment.method}</td>
                      <td>{payment.receipt_number || 'Not available'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      <div className="finance-grid">
        <Link className="finance-card" to="/staff/fee-structures">
          <strong>Fee Structures</strong>
          <span>Create structures and configure fee items.</span>
        </Link>
        <Link className="finance-card" to="/staff/invoices">
          <strong>Invoices</strong>
          <span>Generate invoices and record adjustments.</span>
        </Link>
        <Link className="finance-card" to="/staff/payments/record">
          <strong>Record Payments</strong>
          <span>Record cash, bank transfer or cheque payments.</span>
        </Link>
        <Link className="finance-card" to="/staff/payments/history">
          <strong>Payment History</strong>
          <span>Look up a learner statement by student ID.</span>
        </Link>
        <Link className="finance-card" to="/staff/receipts">
          <strong>Receipts</strong>
          <span>View and print confirmed receipts.</span>
        </Link>
        <Link className="finance-card" to="/staff/class-fee-report">
          <strong>Class Fee Reports</strong>
          <span>Print class invoices, collections and outstanding balances.</span>
        </Link>
      </div>
    </FinanceLayout>
  );
}
