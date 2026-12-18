import { useEffect, useState } from 'react';
import { apiFetch } from '../api/client';

const GRADE_OPTIONS = [
  ['PP1', 'PP1'], ['PP2', 'PP2'],
  ['GRADE_1', 'Grade 1'], ['GRADE_2', 'Grade 2'],
  ['GRADE_3', 'Grade 3'], ['GRADE_4', 'Grade 4'],
  ['GRADE_5', 'Grade 5'], ['GRADE_6', 'Grade 6'],
  ['GRADE_7', 'Grade 7'], ['GRADE_8', 'Grade 8'],
  ['GRADE_9', 'Grade 9'],
];

export default function AdmissionsAdmin() {
  const [applications, setApplications] = useState([]);
  const [credentials, setCredentials] = useState(null);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [selectedApplication, setSelectedApplication] = useState(null);
  const [conversionGrade, setConversionGrade] = useState('GRADE_7');
  const [conversionStream, setConversionStream] = useState('East');

  useEffect(() => {
    apiFetch('/admin/applications/')
      .then((data) => setApplications(data.applications))
      .catch((err) =>
        setError(err.data?.message || 'Could not load applications.')
      );
  }, []);

  async function review(application, status) {
    const note = window.prompt('Decision note (optional):', application.decision_note || '');
    if (note === null) return;
    setError('');
    setMessage('');
    try {
      await apiFetch(`/admin/applications/?id=${application.id}`, {
        method: 'PATCH',
        body: { status, note },
      });
      setApplications((current) =>
        current.map((item) =>
          item.id === application.id
            ? { ...item, status, decision_note: note }
            : item
        )
      );
      setMessage(`Application marked ${status}.`);
    } catch (err) {
      setError(err.data?.message || 'Could not update the application.');
    }
  }

  function openConversion(application) {
    setSelectedApplication(application);
    setConversionGrade(application.grade_applying_for || 'GRADE_7');
    setConversionStream('East');
    setCredentials(null);
    setError('');
  }

  async function convert(confirmedDuplicate = false) {
    if (!selectedApplication) return;
    setError('');
    setMessage('');
    try {
      const data = await apiFetch(
        `/admin/applications/${selectedApplication.id}/convert/`,
        {
          method: 'POST',
          body: {
            grade_level: conversionGrade,
            stream: conversionStream.trim(),
            confirmed_duplicate: confirmedDuplicate,
          },
        }
      );
      setCredentials(data.credentials);
      setSelectedApplication(null);
      setApplications((current) =>
        current.map((item) =>
          item.id === data.application_id
            ? { ...item, status: 'accepted', student_profile_id: data.student_profile_id }
            : item
        )
      );
      setMessage(data.message);
    } catch (err) {
      if (
        err.status === 409 &&
        err.data?.errors?.duplicate_confirmation_required
      ) {
        if (window.confirm('A likely duplicate learner exists. Convert anyway?')) {
          return convert(true);
        }
      }
      setError(err.data?.message || 'Could not convert application.');
    }
  }

  return (
    <section className="page">
      <h1>Admissions</h1>
      {error && <p className="form-error">{error}</p>}
      {message && <p className="success-msg">{message}</p>}

      {credentials && (
        <div className="success-msg">
          <h2>New account credentials</h2>
          <p>Show these credentials once and print them for secure handover.</p>
          {credentials.map((item) => (
            <p key={item.role}>
              {item.role}: {item.identifier} / {item.password}
            </p>
          ))}
          <button
            className="btn btn-outline"
            type="button"
            onClick={() => window.print()}
          >
            Print credentials
          </button>
        </div>
      )}

      {selectedApplication && (
        <div className="finance-panel">
          <h2>Convert {selectedApplication.student_full_name}</h2>
          <label>
            Grade
            <select
              value={conversionGrade}
              onChange={(event) => setConversionGrade(event.target.value)}
            >
              {GRADE_OPTIONS.map(([value, label]) =>
                <option key={value} value={value}>{label}</option>
              )}
            </select>
          </label>
          <label>
            Stream
            <input
              value={conversionStream}
              onChange={(event) => setConversionStream(event.target.value)}
            />
          </label>
          <button
            className="btn btn-primary"
            type="button"
            onClick={() => convert(false)}
          >
            Convert to student and parent accounts
          </button>
          <button
            className="btn btn-outline"
            type="button"
            onClick={() => setSelectedApplication(null)}
          >
            Cancel
          </button>
        </div>
      )}

      <div className="table-scroll">
        <table className="results-table">
          <thead>
            <tr>
              <th>Applicant</th>
              <th>Date of birth</th>
              <th>Grade</th>
              <th>Parent</th>
              <th>Phone</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {applications.map((application) => (
              <tr key={application.id}>
                <td>{application.student_full_name}</td>
                <td>{application.date_of_birth}</td>
                <td>{application.grade_applying_for}</td>
                <td>{application.parent_full_name}</td>
                <td>{application.parent_phone}</td>
                <td>{application.status}</td>
                <td>
                  {application.status !== 'accepted' &&
                    application.status !== 'rejected' && (
                    <>
                      {application.status === 'pending' && (
                        <button
                          type="button"
                          onClick={() => review(application, 'reviewed')}
                        >
                          Review
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => review(application, 'rejected')}
                      >
                        Reject
                      </button>
                      {application.status === 'reviewed' && (
                        <button
                          type="button"
                          onClick={() => openConversion(application)}
                        >
                          Convert
                        </button>
                      )}
                    </>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
