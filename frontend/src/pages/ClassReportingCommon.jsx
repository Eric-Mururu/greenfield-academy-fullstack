import { GRADE_OPTIONS, TERM_OPTIONS } from '../finance/FinanceCommon';
import './ClassReporting.css';

export function ClassReportFilters({
  filters,
  onChange,
  onSubmit,
  includeTerm = false,
  submitLabel = 'Load class',
}) {
  function update(field, value) {
    onChange({ ...filters, [field]: value });
  }

  return (
    <form className="class-report-filters" onSubmit={onSubmit}>
      <label>
        Academic year
        <input
          type="number"
          min="2000"
          max="2100"
          value={filters.academic_year}
          onChange={(event) => update('academic_year', event.target.value)}
          required
        />
      </label>
      <label>
        Grade
        <select
          value={filters.grade_level}
          onChange={(event) => update('grade_level', event.target.value)}
          required
        >
          {GRADE_OPTIONS.map(([value, label]) =>
            <option key={value} value={value}>{label}</option>
          )}
        </select>
      </label>
      <label>
        Stream
        <input
          value={filters.stream}
          onChange={(event) => update('stream', event.target.value)}
          required
        />
      </label>
      {includeTerm && (
        <label>
          Term
          <select
            value={filters.term}
            onChange={(event) => update('term', event.target.value)}
            required
          >
            {TERM_OPTIONS.map(([value, label]) =>
              <option key={value} value={value}>{label}</option>
            )}
          </select>
        </label>
      )}
      <button className="btn btn-navy" type="submit">{submitLabel}</button>
    </form>
  );
}

export function ClassReportHeader({ data, title }) {
  if (!data) return null;
  const { school, filters, generation_date } = data;
  return (
    <header className="class-report-header">
      <h2>{school.name}</h2>
      {school.motto && <p>{school.motto}</p>}
      <p>{school.address} · {school.phone} · {school.email}</p>
      <h3>{title}</h3>
      <p>
        {filters.grade_level} · {filters.stream} ·
        {' '}{filters.term ? `${filters.term} · ` : ''}{filters.academic_year}
      </p>
      <p>Generated: {generation_date}</p>
    </header>
  );
}

export function saveBlob(blob, filename) {
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
}

export function printReport() {
  window.print();
}
