import { useEffect, useState } from 'react';
import { apiFetch } from '../api/client';
import { useSchool } from '../school/SchoolContext';
import {
  FinanceLayout,
  ReceiptPrint,
  StatusBadge,
  errorMessage,
  formatMoney,
} from '../finance/FinanceCommon';

export default function PaymentHistory() {
  const school = useSchool();
  const [studentId, setStudentId] = useState('');
  const [statement, setStatement] = useState(null);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [error, setError] = useState('');
  const [selectedPayment, setSelectedPayment] = useState(null);
  const [paymentList, setPaymentList] = useState({ count: 0, results: [] });
  const [paymentLoading, setPaymentLoading] = useState(false);
  const [paymentFilters, setPaymentFilters] = useState({
    q: '',
    method: '',
    status: '',
  });

  async function loadPayments(event) {
    if (event) event.preventDefault();
    setPaymentLoading(true);
    setError('');
    try {
      const params = new URLSearchParams();
      Object.entries(paymentFilters).forEach(([key, value]) => {
        if (value) params.set(key, value);
      });
      setPaymentList(await apiFetch(`/fees/payments/?${params.toString()}`));
    } catch (err) {
      setError(errorMessage(err, 'Could not load payment history.'));
    } finally {
      setPaymentLoading(false);
    }
  }

  useEffect(() => {
    loadPayments();
  }, []);

  async function loadStatement(event) {
    event.preventDefault();
    setError('');
    setStatement(null);
    const id = Number(studentId);
    if (!Number.isInteger(id) || id <= 0) {
      setError('Enter a valid student ID.');
      return;
    }
    try {
      setStatement(await apiFetch(`/fees/statement/${id}/`));
    } catch (err) {
      setError(errorMessage(err, 'Could not load payment history.'));
    }
  }

  function printReceipt(payment) {
    setSelectedPayment(payment);
    setTimeout(() => window.print(), 0);
  }

  const payments = statement?.payments.filter((payment) => {
    const matchesSearch = !search ||
      String(payment.receipt || '').toLowerCase().includes(search.toLowerCase()) ||
      String(payment.receipt_number || '').toLowerCase().includes(search.toLowerCase());
    const matchesStatus = !status || payment.status === status;
    return matchesSearch && matchesStatus;
  }) || [];

  return (
    <FinanceLayout
      title="Payment history"
      subtitle="Look up a learner statement by student ID."
    >
      {error && <p className="form-error">{error}</p>}

      <form className="finance-form" onSubmit={loadStatement}>
        <label>
          Student ID
          <input
            type="number"
            min="1"
            value={studentId}
            onChange={(event) => setStudentId(event.target.value)}
          />
        </label>
        <button className="btn btn-navy" type="submit">Load statement</button>
      </form>

      {statement && (
        <>
          <div className="finance-grid">
            <div className="finance-card">
              <span>Learner</span>
              <strong>{statement.learner.name}</strong>
            </div>
            <div className="finance-card">
              <span>Admission number</span>
              <strong>{statement.learner.admission_number}</strong>
            </div>
          </div>

          <div className="finance-form-grid">
            <label>
              Search receipt
              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </label>
            <label>
              Payment status
              <select value={status} onChange={(event) => setStatus(event.target.value)}>
                <option value="">All statuses</option>
                <option value="confirmed">Confirmed</option>
                <option value="pending">Pending</option>
                <option value="failed">Failed</option>
              </select>
            </label>
          </div>

          {payments.length === 0 ? (
            <div className="finance-empty">No payment records match the filters.</div>
          ) : (
            <div className="table-scroll">
              <table className="finance-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Amount</th>
                    <th>Method</th>
                    <th>Reference</th>
                    <th>Status</th>
                    <th>Receipt</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {payments.map((payment) => (
                    <tr key={payment.id}>
                      <td>{payment.transaction_date || payment.created_at}</td>
                      <td>{formatMoney(payment.amount)}</td>
                      <td>{payment.method}</td>
                      <td>{payment.reference || 'Not available'}</td>
                      <td><StatusBadge status={payment.status} /></td>
                      <td>{payment.receipt || payment.receipt_number || 'Not available'}</td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-outline"
                          disabled={payment.status !== 'confirmed' || !payment.receipt}
                          onClick={() => printReceipt(payment)}
                        >
                          Print
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}

      <div className="finance-panel">
        <h2>All payment records</h2>
        <form className="finance-form finance-form-grid" onSubmit={loadPayments}>
          <label>
            Search
            <input
              value={paymentFilters.q}
              onChange={(event) =>
                setPaymentFilters({ ...paymentFilters, q: event.target.value })
              }
            />
          </label>
          <label>
            Method
            <select
              value={paymentFilters.method}
              onChange={(event) =>
                setPaymentFilters({ ...paymentFilters, method: event.target.value })
              }
            >
              <option value="">All methods</option>
              <option value="cash">Cash</option>
              <option value="bank_transfer">Bank transfer</option>
              <option value="cheque">Cheque</option>
            </select>
          </label>
          <label>
            Status
            <select
              value={paymentFilters.status}
              onChange={(event) =>
                setPaymentFilters({ ...paymentFilters, status: event.target.value })
              }
            >
              <option value="">All statuses</option>
              <option value="confirmed">Confirmed</option>
              <option value="pending">Pending</option>
              <option value="failed">Failed</option>
            </select>
          </label>
          <button className="btn btn-navy" type="submit">Search payments</button>
        </form>

        {paymentLoading ? (
          <p>Loading payments...</p>
        ) : paymentList.results.length === 0 ? (
          <div className="finance-empty">No payment records match the filters.</div>
        ) : (
          <div className="table-scroll">
            <table className="finance-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Learner</th>
                  <th>Admission</th>
                  <th>Amount</th>
                  <th>Method</th>
                  <th>Reference</th>
                  <th>Status</th>
                  <th>Receipt</th>
                </tr>
              </thead>
              <tbody>
                {paymentList.results.map((payment) => (
                  <tr key={payment.id}>
                    <td>{payment.payment_date}</td>
                    <td>{payment.learner_name}</td>
                    <td>{payment.admission_number}</td>
                    <td>{formatMoney(payment.amount)}</td>
                    <td>{payment.method}</td>
                    <td>{payment.reference || 'Not available'}</td>
                    <td><StatusBadge status={payment.status} /></td>
                    <td>{payment.receipt_number || 'Not available'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>


      <ReceiptPrint
        payment={selectedPayment}
        learner={statement?.learner}
        schoolName={school.name}
      />
    </FinanceLayout>
  );
}
