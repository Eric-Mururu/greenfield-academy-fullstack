import { useEffect, useState, useCallback } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import {
  FileText,
  LogOut,
  TrendingUp,
  Calendar,
  Award,
  CheckCircle2,
  UserCheck,
  BookOpen,
} from 'lucide-react';
import { apiFetch } from '../api/client';
import { useAuth } from '../auth/AuthContext';
import { useSchool } from '../school/SchoolContext';
import {
  FinanceStatementSection,
  ReceiptPrint,
} from '../finance/FinanceCommon';

const RUBRIC_META = {
  EE: { label: 'Exceeding Expectations', band: '80% – 100%', className: 'rubric-ee' },
  ME: { label: 'Meeting Expectations', band: '65% – 79%', className: 'rubric-me' },
  AE: { label: 'Approaching Expectations', band: '50% – 64%', className: 'rubric-ae' },
  BE: { label: 'Below Expectations', band: '0% – 49%', className: 'rubric-be' },
};

export default function PortalDashboard() {
  const { logout } = useAuth();
  const school = useSchool();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [selectedPeriodKey, setSelectedPeriodKey] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [finance, setFinance] = useState(null);
  const [financeError, setFinanceError] = useState('');
  const [selectedPayment, setSelectedPayment] = useState(null);

  const fetchDashboard = useCallback(
    async (periodParams = null) => {
      setLoading(true);
      setError('');
      try {
        let path = '/portal/dashboard/';
        const params = new URLSearchParams();
        if (periodParams) {
          params.set('grade_level', periodParams.grade_level);
          params.set('academic_year', periodParams.academic_year);
          params.set('term', periodParams.term);
          path += `?${params.toString()}`;
        }
        const json = await apiFetch(path);
        setData(json);
        if (json.selected_period?.grade_level) {
          setSelectedPeriodKey(
            `${json.selected_period.grade_level}|${json.selected_period.academic_year}|${json.selected_period.term}`
          );
        }
      } catch (err) {
        setError(err.data?.message || 'Unable to load portal data.');
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    fetchDashboard();
    apiFetch('/fees/statement/')
      .then(setFinance)
      .catch((err) =>
        setFinanceError(err.data?.message || 'Could not load finance information.')
      );
  }, [fetchDashboard]);

  const handlePeriodChange = (e) => {
    const val = e.target.value;
    setSelectedPeriodKey(val);
    const [grade_level, academic_year, term] = val.split('|');
    fetchDashboard({ grade_level, academic_year, term });
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  function printReceipt(payment) {
    setSelectedPayment(payment);
    setTimeout(() => window.print(), 0);
  }

  if (loading && !data) {
    return (
      <section className="portal-section">
        <div className="container">
          <p className="portal-loading">Loading CBC learner profile and academic history...</p>
        </div>

      </section>
    );
  }

  if (error && !data) {
    return (
      <section className="portal-section">
        <div className="container">
          <div className="portal-alert portal-alert-error">{error}</div>
        </div>
      </section>
    );
  }

  const { student, available_periods, rubric_summary, results, term_report, progression } = data;
  const reportLinkQuery = selectedPeriodKey
    ? `?period=${encodeURIComponent(selectedPeriodKey)}`
    : '';

  return (
    <section className="portal-section">
      <div className="container">
        {/* Top Action Bar */}
        <div className="portal-toolbar">
          <div>
            <span className="eyebrow">GREENFIELD ACADEMY CBC PORTAL</span>
            <h1 className="portal-page-title">Learner Academic Dashboard</h1>
          </div>

          <div className="portal-toolbar-actions">
            {available_periods.length > 0 && (
              <div className="period-selector-wrap">
                <Calendar size={16} />
                <select
                  aria-label="Select Grade and Term"
                  value={selectedPeriodKey}
                  onChange={handlePeriodChange}
                  className="period-select"
                >
                  {available_periods.map((p) => {
                    const key = `${p.grade_level}|${p.academic_year}|${p.term}`;
                    return (
                      <option key={key} value={key}>
                        {p.grade_display} — {p.term_display} ({p.academic_year})
                      </option>
                    );
                  })}
                </select>
              </div>
            )}

            <Link to={`/portal/report-form${reportLinkQuery}`} className="btn btn-gold icon-btn">
              <FileText size={16} /> Printable CBC Report Form
            </Link>

            <button type="button" onClick={handleLogout} className="btn btn-outline-navy icon-btn">
              <LogOut size={16} /> Sign Out
            </button>
          </div>
        </div>

        {/* Learner Identity Card */}
        <div className="learner-bio-card">
          <div className="learner-bio-main">
            <div className="learner-avatar">
              {student.full_name
                .split(' ')
                .map((n) => n[0])
                .join('')
                .slice(0, 2)
                .toUpperCase()}
            </div>
            <div>
              <h2>{student.full_name}</h2>
              <div className="learner-meta-row">
                <span>
                  <strong>Adm No:</strong> {student.admission_number}
                </span>
                {student.upi_number && (
                  <span>
                    <strong>UPI / Assessment No:</strong> {student.upi_number}
                  </span>
                )}
                <span>
                  <strong>Current Class:</strong> {student.grade_display} {student.stream}
                </span>
              </div>
            </div>
          </div>

          <div className="learner-bio-side">
            <div className="bio-stat">
              <UserCheck size={16} />
              <span>Guardian: {student.guardian_name || 'Registered Parent'}</span>
            </div>
            <div className="bio-stat">
              <CheckCircle2 size={16} className="text-success" />
              <span>
                Fee Status:{' '}
                {Number(student.fee_balance) <= 0
                  ? 'Cleared'
                  : `Balance KES ${Number(student.fee_balance).toLocaleString()}`}
              </span>
            </div>
          </div>
        </div>

        {financeError && <p className="form-error">{financeError}</p>}

        <FinanceStatementSection
          finance={finance}
          onPrint={printReceipt}
        />

        {/* CBC Rubric Summary Strip */}
        <div className="rubric-summary-grid">
          {(['EE', 'ME', 'AE', 'BE']).map((code) => (
            <div key={code} className={`rubric-stat-card ${RUBRIC_META[code].className}`}>
              <div className="rubric-stat-top">
                <span className="rubric-code-pill">{code}</span>
                <span className="rubric-count">{rubric_summary[code] ?? 0}</span>
              </div>
              <div className="rubric-stat-label">{RUBRIC_META[code].label}</div>
              <div className="rubric-stat-band">Score Band: {RUBRIC_META[code].band}</div>
            </div>
          ))}
        </div>

        {/* Longitudinal Multi-Grade Progression Tracker */}
        {progression && progression.length > 0 && (
          <div className="portal-card">
            <div className="portal-card-header">
              <div>
                <h3>
                  <TrendingUp size={20} /> Longitudinal CBC Performance Progression
                </h3>
                <p>
                  Cumulative academic trajectory across grades and terms up to {student.grade_display}.
                </p>
              </div>
            </div>

            <div className="progression-timeline">
              {progression.map((item) => {
                const isSelected =
                  `${item.grade_level}|${item.academic_year}|${item.term}` === selectedPeriodKey;
                return (
                  <button
                    type="button"
                    key={`${item.grade_level}-${item.academic_year}-${item.term}`}
                    onClick={() => {
                      const key = `${item.grade_level}|${item.academic_year}|${item.term}`;
                      setSelectedPeriodKey(key);
                      fetchDashboard({
                        grade_level: item.grade_level,
                        academic_year: item.academic_year,
                        term: item.term,
                      });
                    }}
                    className={`progression-step ${isSelected ? 'active' : ''}`}
                  >
                    <div className="progression-step-head">
                      <span className="progression-grade">{item.grade_display}</span>
                      <span className={`rubric-badge ${RUBRIC_META[item.overall_rubric]?.className}`}>
                        {item.overall_rubric}
                      </span>
                    </div>
                    <div className="progression-term">
                      {item.term_display} • {item.academic_year}
                    </div>
                    <div className="progression-bar-track">
                      <div
                        className="progression-bar-fill"
                        style={{ width: `${Math.min(100, item.average_score)}%` }}
                      />
                    </div>
                    <div className="progression-footer">
                      <span>Mean: {item.average_score}%</span>
                      <span>
                        {item.ee_count} EE · {item.me_count} ME
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Learning Areas Assessment Breakdown */}
        <div className="portal-card">
          <div className="portal-card-header">
            <div>
              <h3>
                <BookOpen size={20} /> Learning Area Assessments &amp; Facilitator Remarks
              </h3>
              <p>
                Formative (School-Based Assessment) and End-Term Summative competency evaluations.
              </p>
            </div>
          </div>

          {results.length === 0 ? (
            <p className="empty-state">No assessment results recorded for this term yet.</p>
          ) : (
            <div className="table-responsive">
              <table className="cbc-table">
                <thead>
                  <tr>
                    <th>Code</th>
                    <th>Learning Area</th>
                    <th>Formative (SBA)</th>
                    <th>Summative (Exam)</th>
                    <th>Total (%)</th>
                    <th>CBC Rubric</th>
                    <th>Facilitator Remark</th>
                  </tr>
                </thead>
                <tbody>
                  {results.map((r) => (
                    <tr key={r.id}>
                      <td className="mono-code">{r.learning_area_code}</td>
                      <td className="fw-bold">{r.learning_area_name}</td>
                      <td>{Number(r.formative_score).toFixed(0)}%</td>
                      <td>{Number(r.summative_score).toFixed(0)}%</td>
                      <td className="fw-bold">{Number(r.total_score).toFixed(1)}%</td>
                      <td>
                        <span
                          className={`rubric-badge ${RUBRIC_META[r.rubric_level]?.className}`}
                          title={r.rubric_display}
                        >
                          {r.rubric_level} — {r.rubric_display}
                        </span>
                      </td>
                      <td className="remark-cell">{r.facilitator_remark || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Holistic Competencies & Teacher Remarks */}
        {term_report && (
          <div className="portal-remarks-grid">
            <div className="portal-card">
              <h3>
                <Award size={19} /> Core Competencies &amp; Co-Curricular Engagement
              </h3>
              <p className="remark-block">
                <strong>Demonstrated Competencies:</strong>{' '}
                {term_report.core_competencies_notes || 'Not recorded'}
              </p>
              <p className="remark-block">
                <strong>Clubs, Sports &amp; Values:</strong>{' '}
                {term_report.co_curricular_notes || 'Not recorded'}
              </p>
              <p className="remark-block">
                <strong>Term Attendance:</strong> {term_report.days_present} out of{' '}
                {term_report.total_days} school days
              </p>
            </div>

            <div className="portal-card">
              <h3>Class Facilitator &amp; Headteacher Remarks</h3>
              <p className="remark-block">
                <strong>Class Facilitator:</strong>{' '}
                {term_report.class_teacher_remark || 'Pending review.'}
              </p>
              <p className="remark-block">
                <strong>Headteacher:</strong> {term_report.headteacher_remark || 'Pending review.'}
              </p>
              {term_report.next_term_begins && (
                <p className="remark-block text-navy fw-bold">
                  Next Term Opening Date: {term_report.next_term_begins}
                </p>
              )}
            </div>
          </div>
        )}
      </div>
      <ReceiptPrint
        payment={selectedPayment}
        learner={finance?.learner}
        schoolName={school.name}
      />
    </section>
  );
}
