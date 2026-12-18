import { useEffect, useState } from 'react';
import { apiFetch } from '../api/client';
import { useSchool } from '../school/SchoolContext';
import {
  FinanceLayout,
  GRADE_OPTIONS,
  TERM_OPTIONS,
  errorMessage,
  formatMoney,
} from '../finance/FinanceCommon';

export default function Invoices() {
  const school = useSchool();
  const [structures, setStructures] = useState([]);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [generated, setGenerated] = useState([]);
  const [generateDraft, setGenerateDraft] = useState({
    grade_level: 'GRADE_7',
    academic_year: school.current_academic_year || 2027,
    term: school.current_term || 'TERM_1',
    stream: 'East',
    learner_lines: '',
  });
  const [adjustmentDraft, setAdjustmentDraft] = useState({
    invoice_id: '',
    adjustment_type: 'charge',
    description: '',
    reason: '',
    amount: '',
  });
  const [adjustmentResult, setAdjustmentResult] = useState(null);
  const [invoiceList, setInvoiceList] = useState({ count: 0, results: [] });
  const [invoiceLoading, setInvoiceLoading] = useState(false);
  const [invoiceFilters, setInvoiceFilters] = useState({
    q: '',
    grade: '',
    stream: '',
    status: '',
  });

  useEffect(() => {
    apiFetch('/fees/structures/')
      .then(setStructures)
      .catch((err) => setError(errorMessage(err, 'Could not load fee structures.')));
  }, []);

  async function loadInvoices(event) {
    if (event) event.preventDefault();
    setInvoiceLoading(true);
    setError('');
    try {
      const params = new URLSearchParams();
      Object.entries(invoiceFilters).forEach(([key, value]) => {
        if (value) params.set(key, value);
      });
      const data = await apiFetch(`/fees/invoices/?${params.toString()}`);
      setInvoiceList(data);
    } catch (err) {
      setError(errorMessage(err, 'Could not load invoices.'));
    } finally {
      setInvoiceLoading(false);
    }
  }

  useEffect(() => {
    loadInvoices();
  }, []);

  useEffect(() => {
    setGenerateDraft((current) => ({
      ...current,
      academic_year: school.current_academic_year || current.academic_year,
      term: school.current_term || current.term,
    }));
  }, [school.current_academic_year, school.current_term]);

  const matchingStructure = structures.find((structure) =>
    structure.grade_level === generateDraft.grade_level &&
    Number(structure.academic_year) === Number(generateDraft.academic_year) &&
    structure.term === generateDraft.term
  );

  function parseLearners() {
    const lines = generateDraft.learner_lines
      .split('\n')
      .map((line) => line.trim())
      .filter(Boolean);

    if (!lines.length) return undefined;

    return lines.map((line) => {
      const [studentId, itemIds = ''] = line.split('|');
      return {
        student_id: Number(studentId),
        optional_item_ids: itemIds
          .split(',')
          .map((id) => id.trim())
          .filter(Boolean)
          .map(Number),
      };
    });
  }

  async function generateInvoices(event) {
    event.preventDefault();
    setError('');
    setMessage('');
    setGenerated([]);

    const learners = parseLearners();
    if (learners && learners.some((item) =>
      !Number.isInteger(item.student_id) ||
      item.student_id <= 0 ||
      item.optional_item_ids.some((id) => !Number.isInteger(id) || id <= 0)
    )) {
      setError('Learner entries must use student_id|optional_item_ids format.');
      return;
    }

    if (!window.confirm('Generate invoices for this grade, year, term and stream?')) {
      return;
    }

    try {
      const body = {
        grade_level: generateDraft.grade_level,
        academic_year: Number(generateDraft.academic_year),
        term: generateDraft.term,
        stream: generateDraft.stream.trim(),
      };
      if (learners) body.learners = learners;

      const data = await apiFetch('/fees/invoices/generate/', {
        method: 'POST',
        body,
      });
      setGenerated(data.invoices || []);
      setMessage(data.message);
    } catch (err) {
      setError(errorMessage(err, 'Could not generate invoices.'));
    }
  }

  async function adjustInvoice(event) {
    event.preventDefault();
    setError('');
    setMessage('');
    setAdjustmentResult(null);

    const invoiceId = Number(adjustmentDraft.invoice_id);
    const amount = Number(adjustmentDraft.amount);
    if (!Number.isInteger(invoiceId) || invoiceId <= 0) {
      setError('Enter a valid invoice ID.');
      return;
    }
    if (!adjustmentDraft.description.trim() || !adjustmentDraft.reason.trim()) {
      setError('Adjustment description and reason are required.');
      return;
    }
    if (!Number.isFinite(amount) || amount <= 0) {
      setError('Enter a positive adjustment amount.');
      return;
    }

    if (!window.confirm('Apply this invoice adjustment?')) return;

    try {
      const data = await apiFetch(`/fees/invoices/${invoiceId}/adjustments/`, {
        method: 'POST',
        body: {
          adjustment_type: adjustmentDraft.adjustment_type,
          description: adjustmentDraft.description.trim(),
          reason: adjustmentDraft.reason.trim(),
          amount,
        },
      });
      setAdjustmentResult(data);
      setMessage(data.message);
    } catch (err) {
      setError(errorMessage(err, 'Could not adjust the invoice.'));
    }
  }

  return (
    <FinanceLayout
      title="Invoice management"
      subtitle="Generate invoices and apply authorized adjustments."
    >
      {error && <p className="form-error">{error}</p>}
      {message && <p className="success-msg">{message}</p>}

      <div className="finance-panel">
        <h2>Generate invoices</h2>
        <form className="finance-form" onSubmit={generateInvoices}>
          <div className="finance-form-grid">
            <label>
              Grade
              <select
                value={generateDraft.grade_level}
                onChange={(event) =>
                  setGenerateDraft({ ...generateDraft, grade_level: event.target.value })
                }
              >
                {GRADE_OPTIONS.map(([value, label]) =>
                  <option key={value} value={value}>{label}</option>
                )}
              </select>
            </label>
            <label>
              Academic year
              <input
                type="number"
                min="2000"
                max="2100"
                value={generateDraft.academic_year}
                onChange={(event) =>
                  setGenerateDraft({ ...generateDraft, academic_year: event.target.value })
                }
              />
            </label>
            <label>
              Term
              <select
                value={generateDraft.term}
                onChange={(event) =>
                  setGenerateDraft({ ...generateDraft, term: event.target.value })
                }
              >
                {TERM_OPTIONS.map(([value, label]) =>
                  <option key={value} value={value}>{label}</option>
                )}
              </select>
            </label>
            <label>
              Stream
              <input
                value={generateDraft.stream}
                onChange={(event) =>
                  setGenerateDraft({ ...generateDraft, stream: event.target.value })
                }
              />
            </label>
          </div>

          {matchingStructure && (
            <div className="finance-warning">
              Optional fee items in this structure:{' '}
              {matchingStructure.items
                .filter((item) => item.optional && item.is_active)
                .map((item) => `${item.name} (${item.id})`)
                .join(', ') || 'None'}
            </div>
          )}

          <label>
            Selected learners (optional)
            <textarea
              value={generateDraft.learner_lines}
              placeholder={'123|45,67\n124|45'}
              onChange={(event) =>
                setGenerateDraft({
                  ...generateDraft,
                  learner_lines: event.target.value,
                })
              }
            />
            <small className="finance-muted">
              One learner per line: student_id|optional_fee_item_ids.
              Leave blank to generate for every eligible learner in the grade and stream.
            </small>
          </label>

          <button className="btn btn-navy" type="submit">Generate invoices</button>
        </form>
      </div>

      {generated.length > 0 && (
        <div className="finance-panel">
          <h2>Generated invoices</h2>
          <div className="table-scroll">
            <table className="finance-table">
              <thead>
                <tr>
                  <th>Invoice</th>
                  <th>Learner</th>
                  <th>Admission</th>
                  <th>Total</th>
                  <th>Items</th>
                </tr>
              </thead>
              <tbody>
                {generated.map((invoice) => (
                  <tr key={invoice.id}>
                    <td>{invoice.number}</td>
                    <td>{invoice.learner_name}</td>
                    <td>{invoice.admission_number}</td>
                    <td>{formatMoney(invoice.total)}</td>
                    <td>{invoice.items.map((item) => item.name).join(', ')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="finance-panel">
        <h2>Invoice list</h2>
        <form className="finance-form finance-form-grid" onSubmit={loadInvoices}>
          <label>
            Search
            <input
              value={invoiceFilters.q}
              onChange={(event) =>
                setInvoiceFilters({ ...invoiceFilters, q: event.target.value })
              }
            />
          </label>
          <label>
            Grade
            <select
              value={invoiceFilters.grade}
              onChange={(event) =>
                setInvoiceFilters({ ...invoiceFilters, grade: event.target.value })
              }
            >
              <option value="">All grades</option>
              {GRADE_OPTIONS.map(([value, label]) =>
                <option key={value} value={value}>{label}</option>
              )}
            </select>
          </label>
          <label>
            Stream
            <input
              value={invoiceFilters.stream}
              onChange={(event) =>
                setInvoiceFilters({ ...invoiceFilters, stream: event.target.value })
              }
            />
          </label>
          <label>
            Status
            <select
              value={invoiceFilters.status}
              onChange={(event) =>
                setInvoiceFilters({ ...invoiceFilters, status: event.target.value })
              }
            >
              <option value="">All statuses</option>
              <option value="issued">Issued</option>
              <option value="partially_paid">Partially paid</option>
              <option value="paid">Paid</option>
              <option value="cancelled">Cancelled</option>
            </select>
          </label>
          <button className="btn btn-navy" type="submit">Search invoices</button>
        </form>

        {invoiceLoading ? (
          <p>Loading invoices...</p>
        ) : invoiceList.results.length === 0 ? (
          <div className="finance-empty">No invoices match the filters.</div>
        ) : (
          <div className="table-scroll">
            <table className="finance-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Invoice</th>
                  <th>Learner</th>
                  <th>Admission</th>
                  <th>Grade / stream</th>
                  <th>Term</th>
                  <th>Total</th>
                  <th>Balance</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {invoiceList.results.map((invoice) => (
                  <tr key={invoice.id}>
                    <td>{invoice.id}</td>
                    <td>{invoice.number}</td>
                    <td>{invoice.learner_name}</td>
                    <td>{invoice.admission_number}</td>
                    <td>{invoice.grade_name} · {invoice.stream}</td>
                    <td>{invoice.academic_year} · {invoice.term}</td>
                    <td>{formatMoney(invoice.total)}</td>
                    <td>{formatMoney(invoice.balance)}</td>
                    <td>{invoice.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="finance-panel">
        <h2>Invoice adjustment</h2>
        <form className="finance-form" onSubmit={adjustInvoice}>
          <div className="finance-form-grid">
            <label>
              Invoice ID
              <input
                type="number"
                min="1"
                value={adjustmentDraft.invoice_id}
                onChange={(event) =>
                  setAdjustmentDraft({
                    ...adjustmentDraft,
                    invoice_id: event.target.value,
                  })
                }
              />
            </label>
            <label>
              Adjustment type
              <select
                value={adjustmentDraft.adjustment_type}
                onChange={(event) =>
                  setAdjustmentDraft({
                    ...adjustmentDraft,
                    adjustment_type: event.target.value,
                  })
                }
              >
                <option value="charge">Additional charge</option>
                <option value="credit">Fee reduction / credit</option>
              </select>
            </label>
            <label>
              Amount
              <input
                type="number"
                step="0.01"
                min="0.01"
                value={adjustmentDraft.amount}
                onChange={(event) =>
                  setAdjustmentDraft({
                    ...adjustmentDraft,
                    amount: event.target.value,
                  })
                }
              />
            </label>
          </div>
          <label>
            Description
            <input
              value={adjustmentDraft.description}
              maxLength="200"
              onChange={(event) =>
                setAdjustmentDraft({
                  ...adjustmentDraft,
                  description: event.target.value,
                })
              }
            />
          </label>
          <label>
            Reason
            <textarea
              value={adjustmentDraft.reason}
              onChange={(event) =>
                setAdjustmentDraft({
                  ...adjustmentDraft,
                  reason: event.target.value,
                })
              }
            />
          </label>
          <button className="btn btn-navy" type="submit">Apply adjustment</button>
        </form>

        {adjustmentResult && (
          <div className="finance-grid">
            <div className="finance-card">
              <span>Updated total</span>
              <strong>{formatMoney(adjustmentResult.invoice_total)}</strong>
            </div>
            <div className="finance-card">
              <span>Amount paid</span>
              <strong>{formatMoney(adjustmentResult.invoice_paid)}</strong>
            </div>
            <div className="finance-card">
              <span>Outstanding balance</span>
              <strong>{formatMoney(adjustmentResult.invoice_balance)}</strong>
            </div>
          </div>
        )}
      </div>

    </FinanceLayout>
  );
}
