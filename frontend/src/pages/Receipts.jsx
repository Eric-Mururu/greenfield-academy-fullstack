import { useState } from 'react';
import { apiFetch } from '../api/client';
import { useSchool } from '../school/SchoolContext';
import {
  FinanceLayout,
  ReceiptPrint,
  errorMessage,
  formatMoney,
} from '../finance/FinanceCommon';

export default function Receipts() {
  const school = useSchool();
  const [studentId, setStudentId] = useState('');
  const [statement, setStatement] = useState(null);
  const [error, setError] = useState('');
  const [selectedPayment, setSelectedPayment] = useState(null);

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
      setError(errorMessage(err, 'Could not load receipts.'));
    }
  }

  function printReceipt(payment) {
    setSelectedPayment(payment);
    setTimeout(() => window.print(), 0);
  }

  const receipts = statement?.payments.filter((payment) =>
    payment.status === 'confirmed' && payment.receipt
  ) || [];

  return (
    <FinanceLayout
      title="Receipts"
      subtitle="View and print confirmed payment receipts."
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
        <button className="btn btn-navy" type="submit">Load receipts</button>
      </form>

      {statement && (
        <div className="finance-list">
          <div className="finance-card">
            <span>Learner</span>
            <strong>{statement.learner.name}</strong>
            <small>{statement.learner.admission_number}</small>
          </div>

          {receipts.length === 0 ? (
            <div className="finance-empty">No confirmed receipts are available.</div>
          ) : receipts.map((payment) => (
            <article className="finance-item" key={payment.id}>
              <div className="finance-item-head">
                <div>
                  <h2>{payment.receipt}</h2>
                  <p>{formatMoney(payment.amount)} · {payment.method}</p>
                </div>
                <button
                  type="button"
                  className="btn btn-outline"
                  onClick={() => printReceipt(payment)}
                >
                  View / print
                </button>
              </div>
            </article>
          ))}
        </div>
      )}

      <ReceiptPrint
        payment={selectedPayment}
        learner={statement?.learner}
        schoolName={school.name}
      />
    </FinanceLayout>
  );
}
