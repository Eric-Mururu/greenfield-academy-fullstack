import { NavLink } from 'react-router-dom';
import './Finance.css';

export const GRADE_OPTIONS = [
  ['PP1', 'PP1'],
  ['PP2', 'PP2'],
  ['GRADE_1', 'Grade 1'],
  ['GRADE_2', 'Grade 2'],
  ['GRADE_3', 'Grade 3'],
  ['GRADE_4', 'Grade 4'],
  ['GRADE_5', 'Grade 5'],
  ['GRADE_6', 'Grade 6'],
  ['GRADE_7', 'Grade 7'],
  ['GRADE_8', 'Grade 8'],
  ['GRADE_9', 'Grade 9'],
];

export const TERM_OPTIONS = [
  ['TERM_1', 'Term 1'],
  ['TERM_2', 'Term 2'],
  ['TERM_3', 'Term 3'],
];

export function formatMoney(value) {
  const number = Number(value || 0);
  return `KES ${number.toLocaleString('en-KE', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

export function errorMessage(error, fallback = 'Could not complete the request.') {
  return error?.data?.message || error?.message || fallback;
}

export function StatusBadge({ status }) {
  const normalized = String(status || '').toLowerCase();
  return (
    <span className={`finance-status finance-status-${normalized}`}>
      {normalized.replaceAll('_', ' ') || 'unknown'}
    </span>
  );
}

export function FinanceNav() {
  return (
    <nav className="finance-nav" aria-label="Finance navigation">
      <NavLink to="/staff" end>Dashboard</NavLink>
      <NavLink to="/staff/fee-structures">Fee Structures</NavLink>
      <NavLink to="/staff/invoices">Invoices</NavLink>
      <NavLink to="/staff/payments/record">Record Payment</NavLink>
      <NavLink to="/staff/payments/history">Payment History</NavLink>
      <NavLink to="/staff/receipts">Receipts</NavLink>
      <NavLink to="/staff/class-fee-report">Class Fee Reports</NavLink>
    </nav>
  );
}

export function FinanceLayout({ title, subtitle, children }) {
  return (
    <section className="page finance-page">
      <div className="finance-heading">
        <span className="eyebrow">Greenfield Academy Finance</span>
        <h1>{title}</h1>
        {subtitle && <p>{subtitle}</p>}
      </div>
      <FinanceNav />
      {children}
    </section>
  );
}

export function ReceiptPrint({ payment, learner, schoolName }) {
  if (!payment) return null;

  return (
    <div className="print-receipt">
      <h2>{schoolName || 'Greenfield Academy'}</h2>
      <p className="print-receipt-number">
        Receipt {payment.receipt || payment.receipt_number || 'Not available'}
      </p>
      <dl>
        <div><dt>Learner</dt><dd>{learner?.name || 'Not available'}</dd></div>
        <div><dt>Admission number</dt><dd>{learner?.admission_number || 'Not available'}</dd></div>
        <div><dt>Amount received</dt><dd>{formatMoney(payment.amount)}</dd></div>
        <div><dt>Payment method</dt><dd>{payment.method || 'Not available'}</dd></div>
        <div><dt>Transaction reference</dt><dd>{payment.reference || 'Not available'}</dd></div>
        <div><dt>Payment date</dt><dd>{payment.transaction_date || payment.created_at || 'Not available'}</dd></div>
      </dl>
    </div>
  );
}

export function FinanceStatementSection({ finance, onPrint }) {
  if (!finance) return null;

  return (
    <section className="portal-card">
      <div className="portal-card-header">
        <div>
          <h3>My finance summary</h3>
          <p>Fees and payments linked to your learner profile.</p>
        </div>
      </div>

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

      {finance.invoices.length === 0 ? (
        <div className="finance-empty">No invoices are available.</div>
      ) : (
        <div className="finance-list">
          {finance.invoices.map((invoice) => (
            <article className="finance-item" key={invoice.id}>
              <div className="finance-item-head">
                <div>
                  <h3>{invoice.number}</h3>
                  <p>{invoice.academic_year} · {invoice.term}</p>
                </div>
                <StatusBadge status={invoice.status} />
              </div>
              <p>
                Total {formatMoney(invoice.total)} · Paid{' '}
                {formatMoney(invoice.paid)} · Balance{' '}
                {formatMoney(invoice.balance)}
              </p>
              <p>
                Additional charges {formatMoney(invoice.additional_charges)} ·
                Credits {formatMoney(invoice.credits)}
              </p>
              <div className="table-scroll">
                <table className="finance-table">
                  <thead>
                    <tr>
                      <th>Fee item</th>
                      <th>Amount</th>
                      <th>Paid</th>
                      <th>Balance</th>
                    </tr>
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
            </article>
          ))}
        </div>
      )}

      {finance.payments.length > 0 && (
        <>
          <h3>Payment history</h3>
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
                        disabled={payment.status !== 'confirmed' || !payment.receipt}
                        onClick={() => onPrint(payment)}
                      >
                        Print
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}
