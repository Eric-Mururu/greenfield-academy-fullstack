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

const emptyItem = {
  name: '',
  amount: '',
  optional: false,
  allocation_priority: 100,
};

export default function FeeStructures() {
  const school = useSchool();
  const [structures, setStructures] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [structureDraft, setStructureDraft] = useState({
    grade_level: 'GRADE_7',
    academic_year: school.current_academic_year || 2027,
    term: school.current_term || 'TERM_1',
  });
  const [itemDraft, setItemDraft] = useState(emptyItem);
  const [itemStructureId, setItemStructureId] = useState(null);
  const [editingItemId, setEditingItemId] = useState(null);

  async function loadStructures() {
    setLoading(true);
    setError('');
    try {
      setStructures(await apiFetch('/fees/structures/'));
    } catch (err) {
      setError(errorMessage(err, 'Could not load fee structures.'));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadStructures();
  }, []);

  useEffect(() => {
    setStructureDraft((current) => ({
      ...current,
      academic_year: school.current_academic_year || current.academic_year,
      term: school.current_term || current.term,
    }));
  }, [school.current_academic_year, school.current_term]);

  async function createStructure(event) {
    event.preventDefault();
    setError('');
    setMessage('');
    try {
      const created = await apiFetch('/fees/structures/', {
        method: 'POST',
        body: {
          grade_level: structureDraft.grade_level,
          academic_year: Number(structureDraft.academic_year),
          term: structureDraft.term,
        },
      });
      setStructures((current) => [created, ...current]);
      setMessage('Fee structure created successfully.');
    } catch (err) {
      setError(errorMessage(err, 'Could not create the fee structure.'));
    }
  }

  async function toggleStructure(structure) {
    setError('');
    setMessage('');
    try {
      const updated = await apiFetch(`/fees/structures/${structure.id}/`, {
        method: 'PATCH',
        body: { is_active: !structure.is_active },
      });
      setStructures((current) =>
        current.map((item) => item.id === updated.id ? updated : item)
      );
      setMessage(`Fee structure ${updated.is_active ? 'activated' : 'deactivated'}.`);
    } catch (err) {
      setError(errorMessage(err, 'Could not update the fee structure.'));
    }
  }

  function openItemEditor(structure, item = null) {
    setItemStructureId(structure.id);
    setEditingItemId(item?.id || null);
    setItemDraft(item ? {
      name: item.name,
      amount: item.amount,
      optional: item.optional,
      allocation_priority: item.allocation_priority,
    } : emptyItem);
  }

  async function saveItem(event) {
    event.preventDefault();
    setError('');
    setMessage('');

    const amount = Number(itemDraft.amount);
    if (!itemDraft.name.trim() || !Number.isFinite(amount) || amount <= 0) {
      setError('Enter a fee item name and a positive amount.');
      return;
    }

    const body = {
      name: itemDraft.name.trim(),
      amount,
      optional: itemDraft.optional,
      allocation_priority: Number(itemDraft.allocation_priority),
    };

    try {
      const saved = editingItemId
        ? await apiFetch(`/fees/items/${editingItemId}/`, { method: 'PATCH', body })
        : await apiFetch(`/fees/structures/${itemStructureId}/items/`, {
          method: 'POST',
          body,
        });

      setStructures((current) =>
        current.map((structure) => {
          if (structure.id !== itemStructureId) return structure;
          const items = editingItemId
            ? structure.items.map((item) => item.id === saved.id ? saved : item)
            : [...structure.items, saved];
          return { ...structure, items };
        })
      );
      setMessage(editingItemId ? 'Fee item updated.' : 'Fee item added.');
      setItemStructureId(null);
      setEditingItemId(null);
      setItemDraft(emptyItem);
    } catch (err) {
      setError(errorMessage(err, 'Could not save the fee item.'));
    }
  }

  async function archiveItem(item, structureId) {
    if (!window.confirm(`Archive ${item.name}?`)) return;
    setError('');
    setMessage('');
    try {
      await apiFetch(`/fees/items/${item.id}/`, { method: 'DELETE' });
      setStructures((current) =>
        current.map((structure) =>
          structure.id === structureId
            ? {
              ...structure,
              items: structure.items.filter((entry) => entry.id !== item.id),
            }
            : structure
        )
      );
      setMessage('Fee item archived or removed.');
    } catch (err) {
      setError(errorMessage(err, 'Could not archive the fee item.'));
    }
  }

  return (
    <FinanceLayout
      title="Fee structures"
      subtitle="Configure fee items by grade, academic year and term."
    >
      {error && <p className="form-error">{error}</p>}
      {message && <p className="success-msg">{message}</p>}

      <div className="finance-panel">
        <h2>Create fee structure</h2>
        <form className="finance-form finance-form-grid" onSubmit={createStructure}>
          <label>
            Grade
            <select
              value={structureDraft.grade_level}
              onChange={(event) =>
                setStructureDraft({ ...structureDraft, grade_level: event.target.value })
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
              value={structureDraft.academic_year}
              onChange={(event) =>
                setStructureDraft({ ...structureDraft, academic_year: event.target.value })
              }
            />
          </label>
          <label>
            Term
            <select
              value={structureDraft.term}
              onChange={(event) =>
                setStructureDraft({ ...structureDraft, term: event.target.value })
              }
            >
              {TERM_OPTIONS.map(([value, label]) =>
                <option key={value} value={value}>{label}</option>
              )}
            </select>
          </label>
          <button className="btn btn-navy" type="submit">Create structure</button>
        </form>
      </div>

      <div className="finance-warning">
        The backend archives fee items used by invoices. Inactive fee items cannot
        be reactivated by the current API.
      </div>

      {loading ? (
        <p>Loading fee structures...</p>
      ) : structures.length === 0 ? (
        <div className="finance-empty">No fee structures have been created.</div>
      ) : (
        <div className="finance-list">
          {structures.map((structure) => (
            <article className="finance-item" key={structure.id}>
              <div className="finance-item-head">
                <div>
                  <h2>{structure.grade_name}</h2>
                  <p>{structure.term_name} · {structure.academic_year}</p>
                </div>
                <button
                  type="button"
                  className="btn btn-outline"
                  onClick={() => toggleStructure(structure)}
                >
                  {structure.is_active ? 'Deactivate structure' : 'Activate structure'}
                </button>
              </div>

              <div className="table-scroll">
                <table className="finance-table">
                  <thead>
                    <tr>
                      <th>Fee item</th>
                      <th>Amount</th>
                      <th>Type</th>
                      <th>Priority</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {structure.items.map((item) => (
                      <tr key={item.id}>
                        <td>{item.name}</td>
                        <td>{formatMoney(item.amount)}</td>
                        <td>{item.optional ? 'Optional' : 'Mandatory'}</td>
                        <td>{item.allocation_priority}</td>
                        <td>
                          <button
                            type="button"
                            className="btn btn-outline"
                            onClick={() => openItemEditor(structure, item)}
                            disabled={!item.is_active}
                          >
                            Edit
                          </button>
                          <button
                            type="button"
                            className="btn btn-outline"
                            onClick={() => archiveItem(item, structure.id)}
                          >
                            Archive
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <button
                type="button"
                className="btn btn-navy"
                onClick={() => openItemEditor(structure)}
                disabled={!structure.is_active}
              >
                Add fee item
              </button>

              {itemStructureId === structure.id && (
                <form className="finance-form finance-form-grid" onSubmit={saveItem}>
                  <label>
                    Fee item name
                    <input
                      value={itemDraft.name}
                      onChange={(event) =>
                        setItemDraft({ ...itemDraft, name: event.target.value })
                      }
                    />
                  </label>
                  <label>
                    Amount
                    <input
                      type="number"
                      step="0.01"
                      min="0.01"
                      value={itemDraft.amount}
                      onChange={(event) =>
                        setItemDraft({ ...itemDraft, amount: event.target.value })
                      }
                    />
                  </label>
                  <label>
                    Allocation priority
                    <input
                      type="number"
                      min="0"
                      value={itemDraft.allocation_priority}
                      onChange={(event) =>
                        setItemDraft({
                          ...itemDraft,
                          allocation_priority: event.target.value,
                        })
                      }
                    />
                  </label>
                  <label>
                    <input
                      type="checkbox"
                      checked={itemDraft.optional}
                      onChange={(event) =>
                        setItemDraft({ ...itemDraft, optional: event.target.checked })
                      }
                    />
                    Optional fee item
                  </label>
                  <button className="btn btn-navy" type="submit">
                    {editingItemId ? 'Save changes' : 'Add item'}
                  </button>
                </form>
              )}
            </article>
          ))}
        </div>
      )}
    </FinanceLayout>
  );
}
