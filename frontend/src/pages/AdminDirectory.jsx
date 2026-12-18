import { useEffect, useState } from 'react';
import { apiFetch } from '../api/client';

const TABS = [
  ['students', 'Students'],
  ['parents', 'Parents'],
  ['staff', 'Staff'],
  ['classes', 'Classes'],
  ['learning_areas', 'Learning areas'],
];

export default function AdminDirectory() {
  const [directory, setDirectory] = useState(null);
  const [tab, setTab] = useState('students');
  const [query, setQuery] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    apiFetch('/admin/directory/')
      .then(setDirectory)
      .catch((err) =>
        setError(err.data?.message || 'Could not load school directory.')
      );
  }, []);

  if (!directory) {
    return <section className="page"><p>{error || 'Loading...'}</p></section>;
  }

  const rows = (directory[tab] || []).filter((row) =>
    JSON.stringify(row).toLowerCase().includes(query.toLowerCase())
  );

  return (
    <section className="page">
      <h1>School directory</h1>
      <div className="finance-grid">
        {Object.entries(directory.summary).map(([key, value]) => (
          <div className="finance-card" key={key}>
            <span>{key.replaceAll('_', ' ')}</span>
            <strong>{value}</strong>
          </div>
        ))}
      </div>

      <p>
        <strong>Academic years:</strong>{' '}
        {directory.academic_years.join(', ') || 'None'}
        {' · '}<strong>Terms:</strong>{' '}
        {directory.terms.map((term) => term.label).join(', ')}
      </p>

      <div className="toolbar">
        {TABS.map(([value, label]) => (
          <button
            type="button"
            className={tab === value ? 'btn btn-primary' : 'btn btn-outline'}
            key={value}
            onClick={() => setTab(value)}
          >
            {label}
          </button>
        ))}
      </div>

      <label>
        Search
        <input value={query} onChange={(event) => setQuery(event.target.value)} />
      </label>

      {tab === 'students' && (
        <div className="table-scroll">
          <table className="results-table">
            <thead><tr><th>Name</th><th>Admission</th><th>Grade</th><th>Stream</th><th>Parents</th><th>Status</th></tr></thead>
            <tbody>{rows.map((row) => (
              <tr key={row.id}>
                <td>{row.name}</td><td>{row.admission_number}</td><td>{row.grade_name}</td>
                <td>{row.stream}</td><td>{row.parents.join(', ') || 'None'}</td>
                <td>{row.active ? 'Active' : 'Inactive'}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}

      {tab === 'parents' && (
        <div className="table-scroll">
          <table className="results-table">
            <thead><tr><th>Name</th><th>Phone</th><th>Children</th><th>Status</th></tr></thead>
            <tbody>{rows.map((row) => (
              <tr key={row.id}>
                <td>{row.name}</td><td>{row.phone}</td>
                <td>{row.children.map((child) => `${child.name} (${child.admission_number})`).join(', ') || 'None'}</td>
                <td>{row.active ? 'Active' : 'Inactive'}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}

      {tab === 'staff' && (
        <div className="table-scroll">
          <table className="results-table">
            <thead><tr><th>Name</th><th>Staff number</th><th>Role</th><th>Phone</th><th>Status</th></tr></thead>
            <tbody>{rows.map((row) => (
              <tr key={row.id}>
                <td>{row.name}</td><td>{row.staff_number}</td><td>{row.role}</td>
                <td>{row.phone || 'Not available'}</td><td>{row.active ? 'Active' : 'Inactive'}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}

      {tab === 'classes' && (
        <div className="table-scroll">
          <table className="results-table">
            <thead><tr><th>Grade</th><th>Stream</th><th>Year</th><th>Class teacher</th></tr></thead>
            <tbody>{rows.map((row, index) => (
              <tr key={`${row.grade}-${row.stream}-${row.academic_year}-${index}`}>
                <td>{row.grade_name}</td><td>{row.stream}</td><td>{row.academic_year}</td><td>{row.teacher}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}

      {tab === 'learning_areas' && (
        <div className="table-scroll">
          <table className="results-table">
            <thead><tr><th>Name</th><th>Code</th><th>Grade</th></tr></thead>
            <tbody>{rows.map((row) => (
              <tr key={row.id}><td>{row.name}</td><td>{row.code}</td><td>{row.grade_name}</td></tr>
            ))}</tbody>
          </table>
        </div>
      )}

      <h2>Subject assignments</h2>
      <div className="table-scroll">
        <table className="results-table">
          <thead><tr><th>Learning area</th><th>Grade</th><th>Stream</th><th>Year</th><th>Teacher</th></tr></thead>
          <tbody>{directory.subject_assignments.map((row, index) => (
            <tr key={`${row.learning_area_code}-${row.stream}-${row.academic_year}-${index}`}>
              <td>{row.learning_area}</td><td>{row.grade}</td><td>{row.stream}</td>
              <td>{row.academic_year}</td><td>{row.teacher}</td>
            </tr>
          ))}</tbody>
        </table>
      </div>
    </section>
  );
}
