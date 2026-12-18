import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Home from './pages/Home';
import About from './pages/About';
import Contact from './pages/Contact';
import Admissions from './pages/Admissions';
import PortalLogin from './pages/PortalLogin';
import PortalDashboard from './pages/PortalDashboard';
import ReportFormView from './pages/ReportFormView';
import ProtectedRoute from './auth/ProtectedRoute';
import TeacherHome from './pages/TeacherHome';
import TeacherResults from './pages/TeacherResults';
import TeacherClassReports from './pages/TeacherClassReports';
import ParentDashboard from './pages/ParentDashboard';
import AdminHome from './pages/AdminHome';
import AdmissionsAdmin from './pages/AdmissionsAdmin';
import AdminSms from './pages/AdminSms';
import AdminDirectory from './pages/AdminDirectory';
import ChangePassword from './pages/ChangePassword';
import PasswordReset from './pages/PasswordReset';
import BursarDashboard from './pages/BursarDashboard';
import FeeStructures from './pages/FeeStructures';
import Invoices from './pages/Invoices';
import RecordPayment from './pages/RecordPayment';
import PaymentHistory from './pages/PaymentHistory';
import Receipts from './pages/Receipts';
import ClassLists from './pages/ClassLists';
import BulkReportForms from './pages/BulkReportForms';
import ClassFeeReports from './pages/ClassFeeReports';
import './App.css';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Home />} />
          <Route path="about" element={<About />} />
          <Route path="contact" element={<Contact />} />
          <Route path="admissions" element={<Admissions />} />
          <Route path="login" element={<PortalLogin />} />
          <Route path="password-reset" element={<PasswordReset />} />
          <Route path="portal/login" element={<PortalLogin />} />
          <Route path="portal" element={<ProtectedRoute allowedRoles={['STUDENT']}><PortalDashboard /></ProtectedRoute>} />
          <Route path="portal/report-form" element={<ProtectedRoute allowedRoles={['STUDENT']}><ReportFormView /></ProtectedRoute>} />
          <Route path="teacher" element={<ProtectedRoute allowedRoles={['TEACHER', 'ADMIN']}><TeacherHome /></ProtectedRoute>} />
          <Route path="teacher/results/:learningAreaId/:stream" element={<ProtectedRoute allowedRoles={['TEACHER', 'ADMIN']}><TeacherResults /></ProtectedRoute>} />
          <Route path="teacher/class/:gradeLevel/:stream" element={<ProtectedRoute allowedRoles={['TEACHER', 'ADMIN']}><TeacherClassReports /></ProtectedRoute>} />
          <Route path="parent" element={<ProtectedRoute allowedRoles={['PARENT']}><ParentDashboard /></ProtectedRoute>} />
          <Route path="staff" element={<ProtectedRoute allowedRoles={['BURSAR', 'ADMIN']}><BursarDashboard /></ProtectedRoute>} />
          <Route path="staff/fee-structures" element={<ProtectedRoute allowedRoles={['BURSAR', 'ADMIN']}><FeeStructures /></ProtectedRoute>} />
          <Route path="staff/invoices" element={<ProtectedRoute allowedRoles={['BURSAR', 'ADMIN']}><Invoices /></ProtectedRoute>} />
          <Route path="staff/payments/record" element={<ProtectedRoute allowedRoles={['BURSAR', 'ADMIN']}><RecordPayment /></ProtectedRoute>} />
          <Route path="staff/payments/history" element={<ProtectedRoute allowedRoles={['BURSAR', 'ADMIN']}><PaymentHistory /></ProtectedRoute>} />
          <Route path="staff/receipts" element={<ProtectedRoute allowedRoles={['BURSAR', 'ADMIN']}><Receipts /></ProtectedRoute>} />
          <Route path="admin-home" element={<ProtectedRoute allowedRoles={['ADMIN']}><AdminHome /></ProtectedRoute>} />
          <Route path="admin-home/admissions" element={<ProtectedRoute allowedRoles={['ADMIN']}><AdmissionsAdmin /></ProtectedRoute>} />
          <Route path="admin-home/directory" element={<ProtectedRoute allowedRoles={['ADMIN']}><AdminDirectory /></ProtectedRoute>} />
          <Route path="admin-home/sms" element={<ProtectedRoute allowedRoles={['ADMIN']}><AdminSms /></ProtectedRoute>} />
          <Route path="admin-home/class-lists" element={<ProtectedRoute allowedRoles={['ADMIN']}><ClassLists /></ProtectedRoute>} />
          <Route path="admin-home/bulk-report-forms" element={<ProtectedRoute allowedRoles={['ADMIN']}><BulkReportForms /></ProtectedRoute>} />
          <Route path="staff/class-fee-report" element={<ProtectedRoute allowedRoles={['BURSAR', 'ADMIN']}><ClassFeeReports /></ProtectedRoute>} />
          <Route path="change-password" element={<ProtectedRoute allowedRoles={['STUDENT', 'PARENT', 'TEACHER', 'ADMIN', 'BURSAR']}><ChangePassword /></ProtectedRoute>} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
