# Greenfield Academy Pilot Readiness Report

## 1. Existing functionality inspected

- Django models, migrations, serializers, views, URLs and role permissions.
- DRF token authentication, unified login, password change/reset and protected routes.
- Public website pages and form endpoints.
- Admissions, student, parent, teacher and reporting workflows.
- Finance models, services, invoice generation, adjustments, payments, allocations and receipts.
- Existing development database and demo accounts.

## 2. Frontend pages reviewed

- Public: Home, About, Admissions, Contact.
- Authentication: Login, Password Reset, Change Password.
- Student: Portal Dashboard, Printable Report Form.
- Parent: Child switcher, published dashboard, finance statement, PDF download and receipt print.
- Teacher: Dashboard, assessment grid, class report grid.
- Administrator: Dashboard, school directory, admissions, SMS and results publication.
- Bursar: Finance dashboard, fee structures, invoices, payment recording, payment history and receipts.

## 3. Files created

- `frontend/src/pages/AdminDirectory.jsx`
- `frontend/src/pages/PasswordReset.jsx`
- `frontend/src/pages/BursarDashboard.jsx`
- `frontend/src/pages/FeeStructures.jsx`
- `frontend/src/pages/Invoices.jsx`
- `frontend/src/pages/RecordPayment.jsx`
- `frontend/src/pages/PaymentHistory.jsx`
- `frontend/src/pages/Receipts.jsx`
- `frontend/src/finance/FinanceCommon.jsx`
- `frontend/src/finance/Finance.css`
- `backend/school/migrations/0017_invoiceadjustment_invoice_line.py`

## 4. Files modified

- `backend/school/admin_api_views.py`
- `backend/school/auth_views.py`
- `backend/school/fee_views.py`
- `backend/school/models.py`
- `backend/school/services/finance.py`
- `backend/school/tests.py`
- `backend/school/urls.py`
- `backend/config/settings.py`
- `frontend/src/App.jsx`
- `frontend/src/App.css`
- `frontend/src/api/client.js`
- `frontend/src/components/Navbar.jsx`
- `frontend/src/pages/AdminHome.jsx`
- `frontend/src/pages/AdminSms.jsx`
- `frontend/src/pages/Admissions.jsx`
- `frontend/src/pages/AdmissionsAdmin.jsx`
- `frontend/src/pages/Contact.jsx`
- `frontend/src/pages/ParentDashboard.jsx`
- `frontend/src/pages/PortalDashboard.jsx`
- `frontend/src/pages/PortalLogin.jsx`
- `frontend/src/pages/TeacherResults.jsx`

## 5. Features completed

### Public website

- School profile branding is used by navigation and public pages.
- Admissions and contact forms use the shared API client.
- Form errors and success states are displayed.
- Accessible input labels and mobile navigation wrapping were added.

### Authentication

- Unified login and role-based redirects.
- Token persistence and legacy-token migration.
- 401 handling for authenticated requests.
- Forced password change flow.
- Email-based password reset request and confirmation.
- Password reset throttling.

### Administrator

- Admin dashboard links to directory, admissions, SMS and finance.
- Read-only school directory for students, parents, staff, classes, learning areas and subject assignments.
- Admissions review/reject workflow.
- Approved application conversion with grade and stream selection.
- Duplicate confirmation.
- One-time credentials display and print.
- Existing-parent password reset to a temporary password.
- Results publication and missing-result display.

### Parent and student

- Parent child selection and parent-child isolation.
- Published results only.
- Parent finance statement, invoices, payments and receipts.
- Authenticated PDF download.
- Printable student report form.
- Student finance statement and receipt print.

### Teacher

- Assigned classes and learning areas.
- Assessment entry and update.
- Live totals/rubrics.
- Score validation and server-error mapping.
- Class report/attendance entry.

### Finance

- Fee structure and item creation/editing/archive.
- Invoice generation and invoice listing.
- Invoice adjustments and adjustment history endpoint support.
- Manual cash, bank transfer and cheque payments.
- Automatic and explicit allocations.
- Payment history search.
- Bursar summary dashboard.
- Receipt display and print.
- Parent/student statement isolation.

## 6. Backend changes made

- Added `AdminDirectoryView` with administrator-only read-only school records.
- Added application status validation.
- Required reviewed status before conversion.
- Updated existing parent passwords during conversion and enforced password change.
- Added password-reset email delivery and throttling.
- Fixed the M-Pesa callback test setup to use an outstanding invoice item.
- Added tests for directory permissions, admissions conversion and password reset.

## 7. New API endpoints

- `GET /api/admin/directory/`

Existing APIs were connected to the frontend rather than invented:

- `/api/fees/summary/`
- `/api/fees/invoices/`
- `/api/fees/payments/`
- `/api/fees/learners/`
- `/api/fees/learners/eligible/`
- `/api/fees/receipts/<payment_id>/`
- `/api/auth/password-reset/request/`
- `/api/auth/password-reset/confirm/`

## 8. Security and permission improvements

- Frontend route protection remains secondary to backend authorization.
- Admin directory is restricted to `ADMIN`.
- Admissions management remains `ADMIN` only.
- Finance management remains `BURSAR`/`ADMIN`.
- Parent and student finance/receipt endpoints enforce linked learner ownership.
- Parent dashboard and report PDF enforce parent-child links.
- 401 handling clears the authenticated session only for authenticated API calls.
- Password reset responses remain generic.

## 9. Automated test results

Backend:

- `python manage.py check`: passed
- `python manage.py makemigrations --check`: passed
- `python manage.py test`: 12 tests passed

Coverage includes:

- School profile endpoint
- Teacher result permissions and update behavior
- Unpublished dashboard visibility
- Parent-child isolation
- M-Pesa callback replay idempotency
- Admin directory permissions
- Admissions review/conversion and double-conversion protection
- Existing-parent temporary password
- Password reset request/confirm

Frontend:

- `npm run lint`: passed with warnings
- `npm run build`: passed

The build completed successfully and generated the production Vite bundle.

## 10. Build results

- Backend Django checks: passed
- Migration consistency: passed
- Frontend lint: exit 0 with existing React hook and fast-refresh warnings
- Frontend production build: exit 0

## 11. Known bugs and limitations

- No real M-Pesa/STK integration is implemented; the current endpoint is development-only.
- The frontend does not replace Django admin editing for every model.
- Browser automation, screenshots and real device testing have not been performed.
- Password reset email delivery depends on configured SMTP settings.
- SMS provider credentials and real sender approval remain external setup tasks.
- Production HTTPS/Nginx, backup automation and restore testing are not completed in this repository.
- Some React hook warnings remain but do not fail lint or build.

## 12. Features still requiring manual testing

- Public admission/contact form submission on a live browser.
- Role login and redirect for every demo account.
- Wrong-role route rejection.
- Password reset email delivery and code expiry.
- Admissions review, rejection, duplicate confirmation and credential handover.
- Teacher assignment restrictions and result saving.
- Parent PDF download and report print.
- Parent-child isolation using two families.
- Bursar fee structure, invoice, adjustment and payment flows.
- Partial payment allocation and explicit allocation.
- Receipt printing.
- Mobile layout at 360 px.
- Production SMTP/SMS and deployment configuration.

## Feature classification

| Feature | Classification |
|---|---|
| Public website and forms | Implemented but requires manual browser testing |
| Unified login and role redirects | Working and tested automatically at API level; UI requires manual testing |
| Password reset | Implemented but requires SMTP/manual testing |
| Admin directory | Working and tested automatically |
| Admissions review/conversion | Working and tested automatically; credential handover requires manual testing |
| Student management | Implemented as a read-only directory; editing remains in Django admin |
| Parent dashboard and isolation | Implemented and partly tested; PDF/print require manual testing |
| Teacher results and class reports | Implemented and partly tested; UI requires manual testing |
| Results publication | Implemented; incomplete-result behavior requires manual testing |
| Finance dashboard and screens | Implemented; end-to-end finance workflows require manual testing |
| M-Pesa callback replay | Working and tested automatically; real M-Pesa is not implemented |
| SMS | Partially implemented; real provider setup requires manual/external testing |
| Production deployment | Partially implemented; HTTPS, backup and restore require manual deployment testing |
