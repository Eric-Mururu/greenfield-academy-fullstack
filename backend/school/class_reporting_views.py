from django.http import HttpResponse
from django.utils.text import slugify
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .permissions import IsBursar, IsSchoolAdmin, IsStaffMember
from .services.class_reporting import (
    build_bulk_report_pdf,
    build_class_fee_pdf,
    build_class_list_pdf,
    bulk_report_payload,
    class_fee_payload,
    class_list_payload,
    parse_class_filters,
)


def _filters(request, include_term=False):
    try:
        return parse_class_filters(request.query_params, include_term=include_term)
    except ValueError as exc:
        raise exc


def _pdf_response(pdf_bytes, filename):
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


class ClassListView(APIView):
    permission_classes = [IsAuthenticated, IsStaffMember]

    def get(self, request):
        try:
            filters = _filters(request)
        except ValueError as exc:
            return Response({'message': str(exc)}, status=400)
        return Response(class_list_payload(filters))


class ClassListPdfView(APIView):
    permission_classes = [IsAuthenticated, IsStaffMember]

    def get(self, request):
        try:
            filters = _filters(request)
        except ValueError as exc:
            return Response({'message': str(exc)}, status=400)
        data = class_list_payload(filters)
        filename = (
            f"class-list-{filters['academic_year']}-"
            f"{slugify(filters['grade_level'])}-{slugify(filters['stream'])}.pdf"
        )
        return _pdf_response(build_class_list_pdf(data), filename)


class BulkReportFormsView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        try:
            filters = _filters(request, include_term=True)
        except ValueError as exc:
            return Response({'message': str(exc)}, status=400)
        try:
            return Response(bulk_report_payload(filters))
        except PermissionError as exc:
            return Response({'message': str(exc)}, status=403)


class BulkReportFormsPdfView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        try:
            filters = _filters(request, include_term=True)
        except ValueError as exc:
            return Response({'message': str(exc)}, status=400)
        try:
            data = bulk_report_payload(filters)
        except PermissionError as exc:
            return Response({'message': str(exc)}, status=403)
        filename = (
            f"bulk-report-forms-{filters['academic_year']}-{filters['term']}-"
            f"{slugify(filters['grade_level'])}-{slugify(filters['stream'])}.pdf"
        )
        return _pdf_response(build_bulk_report_pdf(data), filename)


class ClassFeeReportView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def get(self, request):
        try:
            filters = _filters(request, include_term=True)
        except ValueError as exc:
            return Response({'message': str(exc)}, status=400)
        return Response(class_fee_payload(filters))


class ClassFeeReportPdfView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def get(self, request):
        try:
            filters = _filters(request, include_term=True)
        except ValueError as exc:
            return Response({'message': str(exc)}, status=400)
        data = class_fee_payload(filters)
        filename = (
            f"class-fee-report-{filters['academic_year']}-{filters['term']}-"
            f"{slugify(filters['grade_level'])}-{slugify(filters['stream'])}.pdf"
        )
        return _pdf_response(build_class_fee_pdf(data), filename)
