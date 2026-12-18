import { useEffect, useState } from 'react';
import { apiFetch } from '../api/client';

export default function AdminSms() {
  const [message, setMessage] = useState('');
  const [target, setTarget] = useState('all');
  const [gradeLevel, setGradeLevel] = useState('GRADE_7');
  const [stream, setStream] = useState('East');
  const [logs, setLogs] = useState([]);
  const [feedback, setFeedback] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    apiFetch('/admin/sms/').then((data) => setLogs(data.logs)).catch((err) => setError(err.data?.message || 'Could not load SMS logs.'));
  }, []);

  async function send() {
    setError('');
    setFeedback('');
    try {
      const body = { message, target };
      if (target === 'grade') body.grade_level = gradeLevel;
      if (target === 'class') {
        body.grade_level = gradeLevel;
        body.stream = stream;
      }
      const data = await apiFetch('/admin/sms/', { method: 'POST', body });
      setFeedback(data.message);
      const refreshed = await apiFetch('/admin/sms/');
      setLogs(refreshed.logs);
    } catch (err) {
      setError(err.data?.message || 'Could not send SMS.');
    }
  }

  return (
    <section className="page">
      <h1>SMS notifications</h1>
      <label>Target
        <select value={target} onChange={(e) => setTarget(e.target.value)}>
          <option value="all">All opted-in parents</option>
          <option value="grade">Selected grade</option>
          <option value="class">Selected class</option>
        </select>
      </label>
      {target !== 'all' && (
        <label>
          Grade
          <input value={gradeLevel} onChange={(e) => setGradeLevel(e.target.value)} />
        </label>
      )}
      {target === 'class' && (
        <label>
          Stream
          <input value={stream} onChange={(e) => setStream(e.target.value)} />
        </label>
      )}
      <label>Message<textarea value={message} onChange={(e) => setMessage(e.target.value)} /></label>
      {error && <p className="form-error">{error}</p>}
      {feedback && <p className="success-msg">{feedback}</p>}
      <button className="btn btn-primary" type="button" onClick={send}>Send SMS</button>
      <h2>Recent messages</h2>
      {logs.map((log) => <p key={log.id}>{log.status}: {log.message}</p>)}
    </section>
  );
}
