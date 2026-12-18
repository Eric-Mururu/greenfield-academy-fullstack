import { useState } from 'react';
import { apiFetch } from '../api/client';
import {
  FinanceLayout,
  errorMessage,
  formatMoney,
} from '../finance/FinanceCommon';

export default function RecordPayment() {
  const [draft, setDraft] = useState({
    admission_number: '',
    amount: '',
    method: 'cash',
    reference: '',
  });
  const [allocations, setAllocations] = useState([]);
  const [allocationDraft, setAllocationDraft] = useState({
    invoice_line_id: '',
    amount: '',
  });
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(null);

  function addAllocation() {
    const lineId = Number(allocationDraft.invoice_line_id);
    const amount = Number(allocationDraft.amount);
    if (!Number.isInteger(lineId) || lineId <= 0 || !Number.isFinite(amount) || amount <= 0) {
      setError('Enter a valid invoice line ID and allocation amount.');
      return;
    }
    setAllocations((current) => [
      ...current,
      { invoice_line_id: lineId, amount },
    ]);
    setAllocationDraft({ invoice_line_id: '', amount: '' });
    setError('');
  }

  async function submit(event) {
    event.preventDefault();
    setError('');
    setSuccess(null);

    const amount = Number(draft.amount);
    if (!draft.admission_number.trim()) {
      setError('Enter the learner admission number.');
      return;
    }
    if (!Number.isFinite(amount) || amount <= 0) {
      setError('Enter a positive payment amount.');
      return;
    }
    if (
      ['bank_transfer', 'cheque'].includes(draft.method) &&
      !draft.reference.trim()
    ) {
      setError('A transaction reference is required for bank transfers and cheques.');
      return;
    }
    if (
      allocations.length > 0 &&
      allocations.reduce((total, item) => total + item.amount, 0) !== amount
    ) {
      setError('Manual allocation amounts must equal the payment amount.');
      return;
    }

    const methodLabel = draft.method.replaceAll('_', ' ');
    if (!window.confirm(
      `Record ${formatMoney(amount)} by ${methodLabel} for ${draft.admission_number.trim()}?`
    )) {
      return;
    }

    try {
      const body = {
        admission_number: draft.admission_number.trim(),
        amount,
        method: draft.method,
        reference: draft.reference.trim(),
      };
      if (allocations.length > 0) body.allocations = allocations;

      const data = await apiFetch('/fees/payments/record/', {
        method: 'POST',
        body,
      });
      setSuccess(data);
    } catch (err) {
      setError(errorMessage(err, 'Could not record the payment.'));
    }
  }

  return (
    <FinanceLayout
      title="Record payment"
      subtitle="Record manual cash, bank transfer or cheque payments."
    >
      {error && <p className="form-error">{error}</p>}

      <div className="finance-panel">
        <form className="finance-form" onSubmit={submit}>
          <div className="finance-form-grid">
            <label>
              Admission number
              <input
                value={draft.admission_number}
                onChange={(event) =>
                  setDraft({ ...draft, admission_number: event.target.value })
                }
              />
            </label>
            <label>
              Payment amount
              <input
                type="number"
                step="0.01"
                min="0.01"
                value={draft.amount}
                onChange={(event) =>
                  setDraft({ ...draft, amount: event.target.value })
                }
              />
            </label>
            <label>
              Payment method
              <select
                value={draft.method}
                onChange={(event) =>
                  setDraft({ ...draft, method: event.target.value })
                }
              >
                <option value="cash">Cash</option>
                <option value="bank_transfer">Bank transfer</option>
                <option value="cheque">Cheque</option>
              </select>
            </label>
            <label>
              Transaction reference
              <input
                value={draft.reference}
                onChange={(event) =>
                  setDraft({ ...draft, reference: event.target.value })
                }
                placeholder={
                  draft.method === 'cash'
                    ? 'Optional for cash'
                    : 'Required'
                }
              />
            </label>
          </div>

          <h3>Manual allocation (optional)</h3>
          <p className="finance-muted">
            Leave this empty for automatic allocation by backend priority.
            If supplied, allocation totals must equal the payment amount.
          </p>
          <div className="finance-form-grid">
            <label>
              Invoice line ID
              <input
                type="number"
                min="1"
                value={allocationDraft.invoice_line_id}
                onChange={(event) =>
                  setAllocationDraft({
                    ...allocationDraft,
                    invoice_line_id: event.target.value,
                  })
                }
              />
            </label>
            <label>
              Allocation amount
              <input
                type="number"
                step="0.01"
                min="0.01"
                value={allocationDraft.amount}
                onChange={(event) =>
                  setAllocationDraft({
                    ...allocationDraft,
                    amount: event.target.value,
                  })
                }
              />
            </label>
          </div>
          <button type="button" className="btn btn-outline" onClick={addAllocation}>
            Add allocation
          </button>

          {allocations.length > 0 && (
            <div className="table-scroll">
              <table className="finance-table">
                <thead>
                  <tr><th>Invoice line ID</th><th>Amount</th><th>Action</th></tr>
                </thead>
                <tbody>
                  {allocations.map((item, index) => (
                    <tr key={`${item.invoice_line_id}-${index}`}>
                      <td>{item.invoice_line_id}</td>
                      <td>{formatMoney(item.amount)}</td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-outline"
                          onClick={() =>
                            setAllocations((current) =>
                              current.filter((_, itemIndex) => itemIndex !== index)
                            )
                          }
                        >
                          Remove
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <button className="btn btn-navy" type="submit">Review and record payment</button>
        </form>
      </div>

      {success && (
        <div className="finance-panel">
          <h2>Payment recorded</h2>
          <div className="finance-grid">
            <div className="finance-card"><span>Receipt</span><strong>{success.receipt_number}</strong></div>
            <div className="finance-card"><span>Amount</span><strong>{formatMoney(success.amount)}</strong></div>
            <div className="finance-card"><span>Method</span><strong>{success.method}</strong></div>
            <div className="finance-card"><span>New fee balance</span><strong>{formatMoney(success.fee_balance)}</strong></div>
          </div>
          <p><strong>Status:</strong> {success.status}</p>
          {success.reference && <p><strong>Reference:</strong> {success.reference}</p>}
        </div>
      )}

      <div className="finance-warning">
        The current backend has no learner-search or outstanding-invoice lookup
        endpoint. Enter the admission number and invoice line IDs directly.
      </div>
    </FinanceLayout>
  );
}
