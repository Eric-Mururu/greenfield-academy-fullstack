import { useEffect, useState } from 'react';
import { apiFetch } from '../api/client';

export default function AdmissionsAdmin() {
const [applications, setApplications] = useState([]);
const [credentials, setCredentials] = useState(null);
const [error, setError] = useState('');

useEffect(() => {
apiFetch('/admin/applications/')
  .then((data) => setApplications(data.applications))
  .catch((err) => setError(err.data?.message || 'Could not load applications.'));
}, []);

async function convert(application) {
setError('');
setCredentials(null);
try {
  const data = await apiFetch(`/admin/applications/${application.id}/convert/`, {
    method: 'POST',
    body: { grade_level: 'GRADE_7', stream: 'East' },
  });
  setCredentials(data.credentials);
  setApplications((current) => current.map((item) => item.id === application.id ? { ...item, status: 'accepted' } : item));
} catch (err) {
  setError(err.data?.message || 'Could not convert application.');
}
}

return (
<section className="page">
  <h1>Admissions</h1>
  {error && <p className="form-error">{error}</p>}
  {credentials && <div className="success-msg"><h2>New account credentials</h2>{credentials.map((item) => <p key={item.role}>{item.role}: {item.identifier} / {item.password}</p>)}</div>}
  <div className="table-scroll">
    <table className="results-table">
      <thead><tr><th>Applicant</th><th>Grade</th><th>Parent</th><th>Status</th><th>Action</th></tr></thead>
      <tbody>{applications.map((app) => (
        <tr key={app.id}>
          <td>{app.student_full_name}</td><td>{app.grade_applying_for}</td><td>{app.parent_full_name}</td><td>{app.status}</td>
          <td>{app.status !== 'accepted' && <button type="button" onClick={() => convert(app)}>Convert</button>}</td>
        </tr>
      ))}</tbody>
    </table>
  </div>
</section>
);
}
