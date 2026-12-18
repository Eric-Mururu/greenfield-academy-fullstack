# Greenfield Academy Class Lists, Bulk Reports and Class Fees

## Existing functionality inspected

- Individual student report PDF at `/api/reports/<student_id>/pdf/`
- Parent/student report PDF downloads
- Published-results visibility through `TermPublication`
- Class report/attendance records through `TermReport`
- Assessment result and rubric calculations
- Invoice, adjustment, payment allocation and confirmed-payment finance calculations
- `invoice_total`, `invoice_paid`, `invoice_balance`, `line_paid`, `line_balance`
- Role permissions for administrators, bursars, teachers, parents and students

The following features did not previously exist:

- Administrator class-list generation
- Combined class report-form PDF generation
- Class-specific fee report generation

## Files created

### Backend

- `backend/school/services/class_reporting.py`
- `backend/school/services/reporting.py`
- `backend/school/class_reporting_views.py`

### Frontend

- `frontend/src/pages/ClassLists.jsx`
- `frontend/src/pages/BulkReportForms.jsx`
- `frontend/src/pages/ClassFeeReports.jsx`
- `frontend/src/pages/ClassReportingCommon.jsx`
- `frontend/src/pages/ClassReporting.css`

### Documentation

- `docs/CLASS_REPORTING.md`

## Files modified

- `backend/school/report_views_extra.py`
- `backend/school/urls.py`
- `backend/school/tests.py`
- `frontend/src/App.jsx`
- `frontend/src/pages/AdminHome.jsx`
- `frontend/src/pages/BursarDashboard.jsx`
- `frontend/src/finance/FinanceCommon.jsx`

## Features implemented

### Class lists

- Administrator page for academic year, grade and stream selection.
- Active learner filtering using `StudentProfile.user.is_active`.
- Admission number, learner name, UPI, guardian and phone display.
- Duplicate prevention through unique student records and ordered query.
- Browser print view.
- PDF download.
- PDF header includes school name, motto, contact, year, grade, stream and generation date.

### Bulk report forms

- Administrator page for year, term, grade and stream selection.
- Only published class-term results are accepted.
- Combined PDF with one report form per learner.
- Separate report sections with page breaks.
- Assessment results, rubric levels and facilitator remarks.
- Attendance, competency notes, co-curricular notes and teacher/headteacher remarks.
- Missing learning areas and missing term reports are clearly identified.
- Existing individual report PDF remains unchanged in behavior and is reused through the shared report story builder.

### Class fee reports

- Bursar and administrator page for year, term, grade and stream selection.
- Active learners in the selected class.
- Total invoiced, confirmed amount paid and outstanding balance per learner.
- Invoice status.
- Charge and credit adjustments.
- Class summary:
  - total invoiced
  - confirmed payments
  - outstanding balances
  - fully paid count
  - partial-payment count
  - unpaid-balance count
- Pending and failed payments are excluded from confirmed collections.
- Existing `invoice_total`, `invoice_paid`, `invoice_balance` and allocation calculations are reused.
- Browser print and PDF download.

## New API endpoints

### Class lists

- `GET /api/admin/class-lists/`
- `GET /api/admin/class-lists/pdf/`

### Bulk report forms

- `GET /api/admin/bulk-report-forms/`
- `GET /api/admin/bulk-report-forms/pdf/`

### Class fee reports

- `GET /api/admin/class-fees/`
- `GET /api/admin/class-fees/pdf/`

## Permissions

- Class lists:
  - `ADMIN`
  - `BURSAR`
  - `TEACHER`
- Bulk report forms:
  - `ADMIN` only
- Class fee reports:
  - `ADMIN`
  - `BURSAR`
- Parent and student access is denied.
- Anonymous access is denied.

The frontend route protection is supplemented by backend permission classes.

## Validation

- Academic year: integer from 2000 through 2100.
- Grade: valid `GradeLevel`.
- Stream: required.
- Term: valid `TermChoice`.
- Bulk report endpoint refuses unpublished class terms.
- Class fee endpoint uses selected academic year and term only.

## Tests added

The following automated tests were added:

- Active class-list filtering
- Duplicate prevention
- Staff permission access
- Parent and anonymous denial
- Class-list PDF response
- Bulk report unpublished rejection
- Published bulk report payload
- Bulk report PDF response
- Class fee totals
- Credit and charge adjustments
- Partial payments
- Fully paid and unpaid invoices
- Pending and failed payment exclusion
- Class fee PDF response
- Teacher denial for class fee endpoint

## Automated test results

- `python manage.py check`: passed
- `python manage.py makemigrations --check`: passed
- `python manage.py test`: 16 tests passed
- `npm run lint`: passed with existing warnings
- `npm run build`: passed

No model changes or migrations were required.

## Browser testing

The new pages were browser-tested at:

- 320px
- 375px
- 430px
- 768px
- 1024px
- 1440px

Tested pages:

- `/admin-home/class-lists`
- `/admin-home/bulk-report-forms`
- `/staff/class-fee-report`

Observed:

- No page-level horizontal overflow.
- Filter forms fit the viewport.
- Wide tables remain inside horizontal scroll containers.
- Finance navigation remains inside its own horizontal scroll container.
- The class list, bulk report preview and fee report rendered with real database data.

Direct PDF endpoint verification:

- Class-list PDF: HTTP 200, `application/pdf`, `%PDF` signature
- Bulk report PDF: HTTP 200, `application/pdf`, `%PDF` signature
- Class fee PDF: HTTP 200, `application/pdf`, `%PDF` signature

## Manual testing still required

- Browser download event and saved filename for all three frontend download buttons.
- Browser print dialog and A4 print preview.
- Safari and Firefox PDF download behavior.
- Real-device touch testing.
- Long learner names, long guardian names and long learning-area names.
- Production-like large class lists and large combined reports.

## Feature classification

| Feature | Classification |
|---|---|
| Class list JSON | Working and tested automatically |
| Class list PDF | Working and tested automatically |
| Class list print view | Implemented and browser-tested |
| Bulk report JSON | Working and tested automatically |
| Bulk report PDF | Working and tested automatically |
| Published-results restriction | Working and tested automatically |
| Class fee JSON | Working and tested automatically |
| Class fee PDF | Working and tested automatically |
| Partial/full/unpaid calculations | Working and tested automatically |
| Credit/charge adjustments | Working and tested automatically |
| Pending/failed payment exclusion | Working and tested automatically |
| Frontend PDF download button | Implemented; browser download event requires manual confirmation |
| Browser print dialog | Implemented; manual browser confirmation required |
