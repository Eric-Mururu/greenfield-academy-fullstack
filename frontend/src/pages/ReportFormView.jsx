import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams, Link } from 'react-router-dom';
import { Printer, ArrowLeft } from 'lucide-react';
import { apiFetch } from '../api/client';

export default function ReportFormView() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const periodParam = searchParams.get('period');

  useEffect(() => {
    let path = '/portal/dashboard/';
    if (periodParam) {
      const [grade_level, academic_year, term] = periodParam.split('|');
      if (grade_level && academic_year && term) {
        path += `?grade_level=${grade_level}&academic_year=${academic_year}&term=${term}`;
      }
    }
    apiFetch(path)
      .then(setData)
      .catch(() => navigate('/login'))
      .finally(() => setLoading(false));
  }, [navigate, periodParam]);

  if (loading || !data) {
    return (
      <section className="portal-section">
        <div className="container">
          <p className="portal-loading">Preparing official CBC report form...</p>
        </div>
      </section>
    );
  }

  const { student, results, term_report, selected_period } = data;
  const activePeriodObj =
    data.available_periods.find(
      (p) =>
        p.grade_level === selected_period.grade_level &&
        p.academic_year === selected_period.academic_year &&
        p.term === selected_period.term
    ) || {};

  const meanScore =
    results.length > 0
      ? (
          results.reduce((acc, item) => acc + Number(item.total_score), 0) / results.length
        ).toFixed(1)
      : '0.0';

  return (
    <section className="report-page-wrapper">
      <div className="container">
        {/* Non-printable action bar */}
        <div className="report-actions no-print">
          <Link to="/portal" className="btn btn-outline-navy icon-btn">
            <ArrowLeft size={16} /> Back to Dashboard
          </Link>
          <button type="button" onClick={() => window.print()} className="btn btn-gold icon-btn">
            <Printer size={16} /> Print / Save Official PDF
          </button>
        </div>

        {/* Printable A4 Sheet */}
        <div className="official-report-sheet">
          {/* Letterhead */}
          <div className="report-letterhead">
            <div className="report-crest">G</div>
            <div className="report-school-info">
              <h1>GREENFIELD ACADEMY</h1>
              <p className="report-motto">Excellence, Integrity &amp; Holistic Competence</p>
              <p className="report-contact-line">
                P.O. Box 1234-80200, Malindi / Knowledge City • Tel: +254 700 123 456 •
                info@greenfieldacademy.ac.ke
              </p>
              <div className="report-banner">
                COMPETENCY-BASED CURRICULUM (CBC) LEARNER TERMLY PROGRESS REPORT
              </div>
            </div>
          </div>

          {/* Learner Details Grid */}
          <div className="report-meta-grid">
            <div>
              <strong>Learner Name:</strong> {student.full_name}
            </div>
            <div>
              <strong>Admission No:</strong> {student.admission_number}
            </div>
            <div>
              <strong>UPI / Assessment No:</strong> {student.upi_number || 'N/A'}
            </div>
            <div>
              <strong>Grade &amp; Stream:</strong>{' '}
              {activePeriodObj.grade_display || student.grade_display} {student.stream}
            </div>
            <div>
              <strong>Term &amp; Year:</strong> {activePeriodObj.term_display || selected_period.term}{' '}
              {selected_period.academic_year}
            </div>
            <div>
              <strong>Attendance:</strong>{' '}
              {term_report ? `${term_report.days_present} / ${term_report.total_days} Days` : 'N/A'}
            </div>
          </div>

          {/* Assessment Table */}
          <div className="table-responsive">
          <table className="report-table">
            <thead>
              <tr>
                <th>Code</th>
                <th>Learning Area</th>
                <th>Formative (SBA)</th>
                <th>Summative (Exam)</th>
                <th>Total (%)</th>
                <th>Rubric</th>
                <th>Facilitator Strand Remarks</th>
              </tr>
            </thead>
            <tbody>
              {results.map((r) => (
                <tr key={r.id}>
                  <td>{r.learning_area_code}</td>
                  <td className="fw-bold">{r.learning_area_name}</td>
                  <td className="text-center">{Number(r.formative_score).toFixed(0)}%</td>
                  <td className="text-center">{Number(r.summative_score).toFixed(0)}%</td>
                  <td className="text-center fw-bold">{Number(r.total_score).toFixed(1)}%</td>
                  <td className="text-center fw-bold">{r.rubric_level}</td>
                  <td>{r.facilitator_remark || 'Satisfactory competency acquisition.'}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <td colSpan="4" className="text-right fw-bold">
                  Term Overall Mean Score:
                </td>
                <td className="text-center fw-bold">{meanScore}%</td>
                <td colSpan="2">Assessed under KICD / KNEC CBC Rubrics</td>
              </tr>
            </tfoot>
          </table>
          </div>

          {/* Rubric Key */}
          <div className="report-rubric-key">
            <strong>CBC Performance Rubric Key:</strong>{' '}
            <span>
              <strong>EE</strong> = Exceeding Expectations (80–100%)
            </span>{' '}
            |{' '}
            <span>
              <strong>ME</strong> = Meeting Expectations (65–79%)
            </span>{' '}
            |{' '}
            <span>
              <strong>AE</strong> = Approaching Expectations (50–64%)
            </span>{' '}
            |{' '}
            <span>
              <strong>BE</strong> = Below Expectations (0–49%)
            </span>
          </div>

          {/* Competencies & Remarks */}
          <div className="report-remarks-section">
            <div className="report-box">
              <strong>Core Competencies &amp; Values Demonstrated:</strong>
              <p>{term_report?.core_competencies_notes || 'Communication, Collaboration & Self-Efficacy.'}</p>
            </div>
            <div className="report-box">
              <strong>Co-Curricular Activities &amp; Talent Development:</strong>
              <p>{term_report?.co_curricular_notes || 'Active participation in school clubs and sports.'}</p>
            </div>
            <div className="report-box">
              <strong>Class Facilitator&apos;s General Comment:</strong>
              <p>{term_report?.class_teacher_remark || 'Steady learner progress throughout the term.'}</p>
            </div>
            <div className="report-box">
              <strong>Headteacher&apos;s Comment:</strong>
              <p>{term_report?.headteacher_remark || 'Promoted / Progressing well in CBC competencies.'}</p>
            </div>
          </div>

          {/* Official Sign-off Footer */}
          <div className="report-signoff-grid">
            <div>
              <div className="sig-line">Class Facilitator Signature</div>
              <small>Closing Date: {term_report?.closing_date || 'End of Term'}</small>
            </div>
            <div>
              <div className="sig-line">Headteacher Signature &amp; Official Stamp</div>
              <small>Next Term Begins: {term_report?.next_term_begins || 'As per school calendar'}</small>
            </div>
            <div>
              <div className="sig-line">Parent / Guardian Signature</div>
              <small>Guardian: {student.guardian_name || 'Parent/Guardian'}</small>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
