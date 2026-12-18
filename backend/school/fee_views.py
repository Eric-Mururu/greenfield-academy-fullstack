from decimal import Decimal, InvalidOperation
from datetime import datetime
import uuid

from django.db import IntegrityError, transaction
from django.db.models import Q, Sum
from django.utils import timezone
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    FeeStructure,
    FeeItem,
    Invoice,
    InvoiceLine,
    InvoiceAdjustment,
    PaymentAllocation,
    Receipt,
    AuditLog,
    LedgerEntry,
    Payment,
    MpesaTransaction,
    SchoolProfile,
    StudentProfile,
    GradeLevel,
    TermChoice,
)
from .permissions import IsParent, IsBursar, get_role
from .services.finance import (
    FinanceError,
    money,
    invoice_total,
    invoice_paid,
    line_paid,
    line_balance,
    sync_invoice_status,
    sync_learner_balance,
    invoice_balance,
    finalize_confirmed_payment,
)


def serialize_fee_item(item):
    return {
        'id': item.id,
        'name': item.name,
        'amount': str(item.amount),
        'optional': item.optional,
        'allocation_priority': item.allocation_priority,
        'is_active': item.is_active,
    }


def serialize_fee_structure(structure):
    return {
        'id': structure.id,
        'grade_level': structure.grade_level,
        'grade_name': structure.get_grade_level_display(),
        'academic_year': structure.academic_year,
        'term': structure.term,
        'term_name': structure.get_term_display(),
        'is_active': structure.is_active,
        'items': [
            serialize_fee_item(item)
            for item in structure.items.all()
        ],
        'created_at': structure.created_at,
        'updated_at': structure.updated_at,
    }


class FinancePagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


def serialize_learner(profile):
    return {
        'id': profile.id,
        'name': profile.user.get_full_name() or profile.user.username,
        'admission_number': profile.admission_number,
        'grade': profile.current_grade,
        'grade_name': profile.get_current_grade_display(),
        'stream': profile.stream,
    }


def serialize_adjustment(adjustment):
    creator = adjustment.created_by
    return {
        'id': adjustment.id,
        'type': adjustment.adjustment_type,
        'description': adjustment.description,
        'reason': adjustment.reason,
        'amount': str(adjustment.amount),
        'date': adjustment.created_at.isoformat(),
        'created_by': (
            creator.get_full_name() or creator.username
            if creator else None
        ),
    }


def serialize_invoice(invoice):
    lines = list(invoice.lines.all())
    adjustments = list(invoice.adjustments.all())
    original_charges = sum(
        (
            line.amount
            for line in lines
            if line.fee_item_id is not None
        ),
        Decimal('0.00'),
    )
    additional_charges = sum(
        (
            adjustment.amount
            for adjustment in adjustments
            if adjustment.adjustment_type == InvoiceAdjustment.AdjustmentType.CHARGE
        ),
        Decimal('0.00'),
    )
    credits = sum(
        (
            adjustment.amount
            for adjustment in adjustments
            if adjustment.adjustment_type == InvoiceAdjustment.AdjustmentType.CREDIT
        ),
        Decimal('0.00'),
    )
    calculated_total = invoice_total(invoice)
    calculated_paid = invoice_paid(invoice)
    calculated_balance = invoice_balance(invoice)

    if invoice.status == Invoice.Status.CANCELLED:
        calculated_status = Invoice.Status.CANCELLED
    elif calculated_balance <= Decimal('0.00'):
        calculated_status = Invoice.Status.PAID
    elif calculated_paid > Decimal('0.00'):
        calculated_status = Invoice.Status.PARTIALLY_PAID
    else:
        calculated_status = Invoice.Status.ISSUED

    return {
        'id': invoice.id,
        'number': invoice.number,
        'learner': serialize_learner(invoice.learner),
        'learner_name': invoice.learner.user.get_full_name()
        or invoice.learner.user.username,
        'admission_number': invoice.learner.admission_number,
        'grade': invoice.learner.current_grade,
        'grade_name': invoice.learner.get_current_grade_display(),
        'stream': invoice.learner.stream,
        'academic_year': invoice.academic_year,
        'term': invoice.term,
        'status': calculated_status,
        'created_at': invoice.issued_at.isoformat(),
        'original_charges': str(original_charges),
        'additional_charges': str(additional_charges),
        'credits': str(credits),
        'subtotal': str(original_charges),
        'total': str(calculated_total),
        'confirmed_payments': str(calculated_paid),
        'paid': str(calculated_paid),
        'outstanding_balance': str(max(calculated_balance, Decimal('0.00'))),
        'balance': str(max(calculated_balance, Decimal('0.00'))),
        'items': [{
            'id': line.id,
            'fee_item_id': line.fee_item_id,
            'name': line.name,
            'amount': str(line.amount),
            'paid': str(line_paid(line)),
            'balance': str(line_balance(line)),
            'allocation_priority': line.allocation_priority,
            'optional': (
                line.fee_item.optional
                if line.fee_item_id else False
            ),
        } for line in lines],
        'adjustments': [
            serialize_adjustment(adjustment)
            for adjustment in adjustments
        ],
    }


class FeeStructureListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def get(self, request):
        structures = FeeStructure.objects.prefetch_related('items').all()
        return Response([
            serialize_fee_structure(structure)
            for structure in structures
        ])

    def post(self, request):
        grade_level = request.data.get('grade_level')
        academic_year = request.data.get('academic_year')
        term = request.data.get('term')

        if grade_level not in GradeLevel.values:
            return Response({'message': 'Select a valid grade level.'}, status=400)

        if term not in TermChoice.values:
            return Response({'message': 'Select a valid term.'}, status=400)

        try:
            academic_year = int(academic_year)
            if academic_year < 2000 or academic_year > 2100:
                raise ValueError
        except (TypeError, ValueError):
            return Response({'message': 'Enter a valid academic year.'}, status=400)

        try:
            structure = FeeStructure.objects.create(
                grade_level=grade_level,
                academic_year=academic_year,
                term=term,
            )
        except IntegrityError:
            return Response({
                'message': 'A fee structure already exists for this grade, year and term.'
            }, status=400)

        return Response(serialize_fee_structure(structure), status=201)


class FeeStructureDetailView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def get(self, request, structure_id):
        structure = FeeStructure.objects.prefetch_related('items').filter(
            pk=structure_id
        ).first()

        if not structure:
            return Response({'message': 'Fee structure not found.'}, status=404)

        return Response(serialize_fee_structure(structure))

    def patch(self, request, structure_id):
        structure = FeeStructure.objects.filter(pk=structure_id).first()

        if not structure:
            return Response({'message': 'Fee structure not found.'}, status=404)

        if 'is_active' in request.data:
            if not isinstance(request.data['is_active'], bool):
                return Response({'message': 'is_active must be true or false.'}, status=400)
            structure.is_active = request.data['is_active']
            structure.save(update_fields=['is_active', 'updated_at'])

        return Response(serialize_fee_structure(structure))


class FeeItemListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def post(self, request, structure_id):
        structure = FeeStructure.objects.filter(
            pk=structure_id,
            is_active=True,
        ).first()

        if not structure:
            return Response({
                'message': 'Active fee structure not found.'
            }, status=404)

        name = str(request.data.get('name') or '').strip()
        if not name:
            return Response({'message': 'Fee item name is required.'}, status=400)

        try:
            amount = Decimal(str(request.data.get('amount')))
            if not amount.is_finite() or amount <= 0:
                raise InvalidOperation
            if amount.as_tuple().exponent < -2:
                return Response({
                    'message': 'Amount cannot have more than two decimal places.'
                }, status=400)
        except (InvalidOperation, TypeError, ValueError):
            return Response({'message': 'Enter a valid positive amount.'}, status=400)

        optional = request.data.get('optional', False)
        if not isinstance(optional, bool):
            return Response({'message': 'optional must be true or false.'}, status=400)

        try:
            priority = int(request.data.get('allocation_priority', 100))
            if priority < 0:
                raise ValueError
        except (TypeError, ValueError):
            return Response({'message': 'Allocation priority must be zero or greater.'}, status=400)

        try:
            item = FeeItem.objects.create(
                structure=structure,
                name=name,
                amount=amount,
                optional=optional,
                allocation_priority=priority,
            )
        except IntegrityError:
            return Response({
                'message': 'An item with this name already exists in this fee structure.'
            }, status=400)

        return Response(serialize_fee_item(item), status=201)


class FeeItemDetailView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def patch(self, request, item_id):
        item = FeeItem.objects.filter(pk=item_id).first()

        if not item:
            return Response({'message': 'Fee item not found.'}, status=404)

        if not item.is_active and request.data.get('is_active') is not True:
            return Response({'message': 'This fee item is inactive.'}, status=400)

        if 'is_active' in request.data:
            if not isinstance(request.data['is_active'], bool):
                return Response({'message': 'is_active must be true or false.'}, status=400)
            item.is_active = request.data['is_active']

        if 'name' in request.data:
            name = str(request.data['name']).strip()
            if not name:
                return Response({'message': 'Fee item name cannot be empty.'}, status=400)
            item.name = name

        if 'amount' in request.data:
            try:
                amount = Decimal(str(request.data['amount']))
                if not amount.is_finite() or amount <= 0:
                    raise InvalidOperation
                if amount.as_tuple().exponent < -2:
                    return Response({
                        'message': 'Amount cannot have more than two decimal places.'
                    }, status=400)
                item.amount = amount
            except (InvalidOperation, TypeError, ValueError):
                return Response({'message': 'Enter a valid positive amount.'}, status=400)

        if 'optional' in request.data:
            if not isinstance(request.data['optional'], bool):
                return Response({'message': 'optional must be true or false.'}, status=400)
            item.optional = request.data['optional']

        if 'allocation_priority' in request.data:
            try:
                priority = int(request.data['allocation_priority'])
                if priority < 0:
                    raise ValueError
                item.allocation_priority = priority
            except (TypeError, ValueError):
                return Response({'message': 'Allocation priority must be zero or greater.'}, status=400)

        try:
            item.save()
        except IntegrityError:
            return Response({
                'message': 'An item with this name already exists in this fee structure.'
            }, status=400)

        return Response(serialize_fee_item(item))

    def delete(self, request, item_id):
        item = FeeItem.objects.filter(pk=item_id).first()

        if not item:
            return Response({'message': 'Fee item not found.'}, status=404)

        if InvoiceLine.objects.filter(fee_item=item).exists():
            item.is_active = False
            item.save(update_fields=['is_active', 'updated_at'])
            return Response({
                'message': 'This item is already used in an invoice. It has been archived instead of deleted.',
                'item': serialize_fee_item(item),
            })

        item.delete()
        return Response({'message': 'Fee item removed successfully.'})


class BursarFinanceSummaryView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def get(self, request):
        invoices = Invoice.objects.exclude(
            status=Invoice.Status.CANCELLED,
        ).prefetch_related(
            'lines__allocations',
            'adjustments',
        )

        total_invoiced = Decimal('0.00')
        total_collected = Decimal('0.00')
        total_outstanding = Decimal('0.00')
        outstanding_learner_ids = set()

        for invoice in invoices:
            total_invoiced += invoice_total(invoice)
            total_collected += invoice_paid(invoice)
            balance = max(invoice_balance(invoice), Decimal('0.00'))
            total_outstanding += balance
            if balance > Decimal('0.00'):
                outstanding_learner_ids.add(invoice.learner_id)

        recent = Payment.objects.filter(
            status=Payment.Status.CONFIRMED,
        ).select_related(
            'learner__user',
            'receipt',
        ).order_by('-transaction_date', '-created_at')[:10]

        recent_transactions = [{
            'id': payment.id,
            'learner_name': (
                payment.learner.user.get_full_name()
                or payment.learner.user.username
            ),
            'admission_number': payment.learner.admission_number,
            'amount': str(payment.amount),
            'method': payment.method,
            'reference': payment.reference,
            'status': payment.status,
            'payment_date': (
                payment.transaction_date or payment.created_at
            ).isoformat(),
            'receipt_number': (
                payment.receipt.number
                if hasattr(payment, 'receipt')
                else None
            ),
        } for payment in recent]

        category_rows = PaymentAllocation.objects.filter(
            payment__status=Payment.Status.CONFIRMED,
            invoice_line__invoice__status__in=[
                Invoice.Status.ISSUED,
                Invoice.Status.PARTIALLY_PAID,
                Invoice.Status.PAID,
            ],
        ).values(
            'invoice_line__name',
        ).annotate(
            amount=Sum('amount'),
        ).order_by('invoice_line__name')

        return Response({
            'total_invoiced': str(total_invoiced),
            'total_collected': str(total_collected),
            'total_confirmed_payments': str(total_collected),
            'total_outstanding': str(total_outstanding),
            'learners_with_outstanding': len(outstanding_learner_ids),
            'recent_transactions': recent_transactions,
            'collection_by_category': [{
                'category': row['invoice_line__name'],
                'amount': str(row['amount']),
            } for row in category_rows],
        })


class LearnerSearchView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def get(self, request):
        query = str(request.query_params.get('q') or '').strip()
        grade = request.query_params.get('grade')
        stream = str(request.query_params.get('stream') or '').strip()

        learners = StudentProfile.objects.select_related('user').all()

        if query:
            learners = learners.filter(
                Q(user__first_name__icontains=query)
                | Q(user__last_name__icontains=query)
                | Q(user__username__icontains=query)
                | Q(admission_number__icontains=query)
            )
        if grade:
            if grade not in GradeLevel.values:
                return Response({'message': 'Select a valid grade level.'}, status=400)
            learners = learners.filter(current_grade=grade)
        if stream:
            learners = learners.filter(stream__iexact=stream)

        return Response([
            serialize_learner(learner)
            for learner in learners.order_by('admission_number')[:100]
        ])


class EligibleLearnersView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def get(self, request):
        grade = request.query_params.get('grade')
        stream = str(request.query_params.get('stream') or '').strip()
        academic_year = request.query_params.get('academic_year')
        term = request.query_params.get('term')

        if grade not in GradeLevel.values:
            return Response({'message': 'Select a valid grade level.'}, status=400)
        if not stream:
            return Response({'message': 'Stream is required.'}, status=400)
        if term not in TermChoice.values:
            return Response({'message': 'Select a valid term.'}, status=400)
        try:
            academic_year = int(academic_year)
            if academic_year < 2000 or academic_year > 2100:
                raise ValueError
        except (TypeError, ValueError):
            return Response({'message': 'Enter a valid academic year.'}, status=400)

        learners = StudentProfile.objects.filter(
            current_grade=grade,
            stream__iexact=stream,
        ).exclude(
            invoices__academic_year=academic_year,
            invoices__term=term,
        ).select_related('user').order_by('admission_number')

        return Response([
            serialize_learner(learner)
            for learner in learners
        ])


class LearnerInvoicesView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def get(self, request, student_id):
        learner = StudentProfile.objects.filter(pk=student_id).first()
        if not learner:
            return Response({'message': 'Learner not found.'}, status=404)

        invoices = Invoice.objects.filter(
            learner=learner,
        ).select_related(
            'learner__user',
        ).prefetch_related(
            'lines__fee_item',
            'lines__allocations',
            'adjustments__created_by',
        ).order_by('-issued_at')

        return Response([
            serialize_invoice(invoice)
            for invoice in invoices
        ])


class InvoiceListView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def get(self, request):
        query = str(request.query_params.get('q') or '').strip()
        grade = request.query_params.get('grade')
        stream = str(request.query_params.get('stream') or '').strip()
        academic_year = request.query_params.get('academic_year')
        term = request.query_params.get('term')
        status = request.query_params.get('status')

        invoices = Invoice.objects.select_related(
            'learner__user',
        ).prefetch_related(
            'lines__fee_item',
            'lines__allocations',
            'adjustments__created_by',
        )

        if query:
            invoices = invoices.filter(
                Q(learner__user__first_name__icontains=query)
                | Q(learner__user__last_name__icontains=query)
                | Q(learner__user__username__icontains=query)
                | Q(learner__admission_number__icontains=query)
                | Q(number__icontains=query)
            )
        if grade:
            if grade not in GradeLevel.values:
                return Response({'message': 'Select a valid grade level.'}, status=400)
            invoices = invoices.filter(learner__current_grade=grade)
        if stream:
            invoices = invoices.filter(learner__stream__iexact=stream)
        if academic_year:
            try:
                academic_year = int(academic_year)
            except (TypeError, ValueError):
                return Response({'message': 'Enter a valid academic year.'}, status=400)
            invoices = invoices.filter(academic_year=academic_year)
        if term:
            if term not in TermChoice.values:
                return Response({'message': 'Select a valid term.'}, status=400)
            invoices = invoices.filter(term=term)
        if status:
            if status not in Invoice.Status.values:
                return Response({'message': 'Select a valid invoice status.'}, status=400)
            invoices = invoices.filter(status=status)

        paginator = FinancePagination()
        page = paginator.paginate_queryset(
            invoices.order_by('-issued_at'),
            request,
        )
        return paginator.get_paginated_response([
            serialize_invoice(invoice)
            for invoice in page
        ])


class InvoiceDetailView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def get(self, request, invoice_id):
        invoice = Invoice.objects.filter(pk=invoice_id).select_related(
            'learner__user',
        ).prefetch_related(
            'lines__fee_item',
            'lines__allocations',
            'adjustments__created_by',
        ).first()
        if not invoice:
            return Response({'message': 'Invoice not found.'}, status=404)
        return Response(serialize_invoice(invoice))


class InvoiceGenerateView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def post(self, request):
        grade_level = request.data.get('grade_level')
        academic_year = request.data.get('academic_year')
        term = request.data.get('term')
        stream = str(request.data.get('stream') or '').strip()
        learners_data = request.data.get('learners')

        if grade_level not in GradeLevel.values:
            return Response({'message': 'Select a valid grade level.'}, status=400)

        if term not in TermChoice.values:
            return Response({'message': 'Select a valid term.'}, status=400)

        try:
            academic_year = int(academic_year)
            if academic_year < 2000 or academic_year > 2100:
                raise ValueError
        except (TypeError, ValueError):
            return Response({'message': 'Enter a valid academic year.'}, status=400)

        if not stream:
            return Response({'message': 'Stream is required.'}, status=400)

        if learners_data is not None and not isinstance(learners_data, list):
            return Response({'message': 'Learners must be a list.'}, status=400)

        try:
            with transaction.atomic():
                structure = FeeStructure.objects.select_for_update().filter(
                    grade_level=grade_level,
                    academic_year=academic_year,
                    term=term,
                    is_active=True,
                ).first()

                if not structure:
                    return Response({
                        'message': 'No active fee structure exists for this grade, year and term.'
                    }, status=404)

                active_items = list(
                    structure.items.filter(is_active=True).order_by(
                        'allocation_priority', 'name'
                    )
                )

                mandatory_items = [
                    item for item in active_items if not item.optional
                ]

                optional_items = {
                    item.id: item
                    for item in active_items if item.optional
                }

                if not mandatory_items:
                    return Response({
                        'message': 'The fee structure has no active mandatory fee items.'
                    }, status=400)

                learners = StudentProfile.objects.filter(
                    current_grade=grade_level,
                    stream=stream,
                ).order_by('id')

                if learners_data is not None:
                    learner_options = {}

                    for entry in learners_data:
                        if not isinstance(entry, dict):
                            return Response({
                                'message': 'Each learner entry must be an object.'
                            }, status=400)

                        try:
                            learner_id = int(entry.get('student_id'))
                        except (TypeError, ValueError):
                            return Response({
                                'message': 'Each learner must have a valid student_id.'
                            }, status=400)

                        if learner_id in learner_options:
                            return Response({
                                'message': 'A learner was selected more than once.'
                            }, status=400)

                        selected_ids = entry.get('optional_item_ids', [])

                        if not isinstance(selected_ids, list):
                            return Response({
                                'message': 'optional_item_ids must be a list.'
                            }, status=400)

                        try:
                            selected_ids = [int(value) for value in selected_ids]
                        except (TypeError, ValueError):
                            return Response({
                                'message': 'Optional fee item IDs must be valid integers.'
                            }, status=400)

                        if len(selected_ids) != len(set(selected_ids)):
                            return Response({
                                'message': 'An optional fee item was selected more than once.'
                            }, status=400)

                        if any(item_id not in optional_items for item_id in selected_ids):
                            return Response({
                                'message': 'One or more selected optional items are invalid, inactive or do not belong to this fee structure.'
                            }, status=400)

                        learner_options[learner_id] = selected_ids

                    if not learner_options:
                        return Response({
                            'message': 'Select at least one learner.'
                        }, status=400)

                    learners = learners.filter(id__in=learner_options.keys())

                    if learners.count() != len(learner_options):
                        return Response({
                            'message': 'One or more selected learners do not belong to this grade and stream.'
                        }, status=400)
                else:
                    learner_options = {}

                learner_list = list(learners)

                if not learner_list:
                    return Response({
                        'message': 'No learners were found for this grade and stream.'
                    }, status=404)

                learner_ids = [learner.id for learner in learner_list]

                existing = Invoice.objects.filter(
                    learner_id__in=learner_ids,
                    academic_year=academic_year,
                    term=term,
                ).values_list('learner__admission_number', flat=True)

                existing_numbers = list(existing)

                if existing_numbers:
                    return Response({
                        'message': 'Some learners already have invoices for this academic year and term.',
                        'learners': existing_numbers,
                    }, status=400)

                grade_code = {
                    'PP1': 'PP1',
                    'PP2': 'PP2',
                }.get(grade_level, grade_level.replace('GRADE_', 'G'))

                term_code = term.replace('TERM_', 'T')
                prefix = f'GFA-{grade_code}-{academic_year}-{term_code}-'

                latest_number = Invoice.objects.filter(
                    number__startswith=prefix
                ).order_by('-number').values_list('number', flat=True).first()

                sequence = int(latest_number.rsplit('-', 1)[-1]) if latest_number else 0

                created_invoices = []

                for learner in learner_list:
                    selected_ids = learner_options.get(learner.id, [])

                    invoice_items = mandatory_items + [
                        optional_items[item_id] for item_id in selected_ids
                    ]

                    sequence += 1
                    invoice_number = f'{prefix}{sequence:05d}'

                    invoice = Invoice.objects.create(
                        learner=learner,
                        academic_year=academic_year,
                        term=term,
                        number=invoice_number,
                        created_by=request.user,
                    )

                    InvoiceLine.objects.bulk_create([
                        InvoiceLine(
                            invoice=invoice,
                            fee_item=item,
                            name=item.name,
                            amount=item.amount,
                            allocation_priority=item.allocation_priority,
                        )
                        for item in invoice_items
                    ])

                    total = sum(
                        (item.amount for item in invoice_items),
                        Decimal('0.00'),
                    )

                    created_invoices.append({
                        'id': invoice.id,
                        'number': invoice.number,
                        'admission_number': learner.admission_number,
                        'learner_name': learner.user.get_full_name(),
                        'total': str(total),
                        'items': [
                            {
                                'name': item.name,
                                'amount': str(item.amount),
                                'optional': item.optional,
                            }
                            for item in invoice_items
                        ],
                    })

        except IntegrityError:
            return Response({
                'message': 'Invoice generation encountered a duplicate or database conflict. No invoices were created.'
            }, status=409)

        return Response({
            'message': 'Invoices generated successfully.',
            'count': len(created_invoices),
            'invoices': created_invoices,
        }, status=201)


class InvoiceAdjustmentView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def get(self, request, invoice_id):
        invoice = Invoice.objects.filter(pk=invoice_id).first()
        if not invoice:
            return Response({'message': 'Invoice not found.'}, status=404)

        adjustments = invoice.adjustments.select_related(
            'created_by',
        ).order_by('created_at')
        return Response([
            serialize_adjustment(adjustment)
            for adjustment in adjustments
        ])

    def post(self, request, invoice_id):
        adjustment_type = request.data.get('adjustment_type')
        description = str(request.data.get('description', '')).strip()
        reason = str(request.data.get('reason', '')).strip()

        if adjustment_type not in InvoiceAdjustment.AdjustmentType.values:
            return Response({'message': 'Select a valid adjustment type.'}, status=400)

        if not description or len(description) > 200:
            return Response({'message': 'Enter a description of up to 200 characters.'}, status=400)

        if not reason:
            return Response({'message': 'Provide a reason for this adjustment.'}, status=400)

        try:
            amount = money(request.data.get('amount'))
        except FinanceError as exc:
            return Response({'message': str(exc)}, status=400)

        if amount <= Decimal('0.00'):
            return Response({'message': 'Adjustment amount must be positive.'}, status=400)

        try:
            with transaction.atomic():
                invoice = Invoice.objects.select_for_update().select_related(
                    'learner'
                ).get(pk=invoice_id)

                if invoice.status == Invoice.Status.CANCELLED:
                    return Response({'message': 'Cancelled invoices cannot be adjusted.'}, status=400)

                if adjustment_type == InvoiceAdjustment.AdjustmentType.CREDIT:
                    outstanding = invoice_balance(invoice)

                    if amount > outstanding:
                        return Response({
                            'message': 'Credit cannot exceed the outstanding invoice balance.',
                            'outstanding': str(max(outstanding, Decimal('0.00'))),
                        }, status=400)

                    adjustment = InvoiceAdjustment.objects.create(
                        invoice=invoice,
                        adjustment_type=adjustment_type,
                        description=description,
                        reason=reason,
                        amount=amount,
                        created_by=request.user,
                    )

                else:
                    line = InvoiceLine.objects.create(
                        invoice=invoice,
                        name=description,
                        amount=amount,
                        allocation_priority=100,
                    )

                    adjustment = InvoiceAdjustment.objects.create(
                        invoice=invoice,
                        invoice_line=line,
                        adjustment_type=adjustment_type,
                        description=description,
                        reason=reason,
                        amount=amount,
                        created_by=request.user,
                    )

                invoice.refresh_from_db()
                sync_invoice_status(invoice)
                learner_balance = sync_learner_balance(invoice.learner)

                AuditLog.objects.create(
                    actor=request.user,
                    action='invoice_adjustment_created',
                    target_type='InvoiceAdjustment',
                    target_id=str(adjustment.pk),
                    details={
                        'invoice_id': invoice.pk,
                        'invoice_number': invoice.number,
                        'learner_id': invoice.learner_id,
                        'adjustment_type': adjustment_type,
                        'description': description,
                        'reason': reason,
                        'amount': str(amount),
                    },
                )

                return Response({
                    'message': 'Invoice adjustment created successfully.',
                    'adjustment': {
                        'id': adjustment.pk,
                        'type': adjustment.adjustment_type,
                        'description': adjustment.description,
                        'reason': adjustment.reason,
                        'amount': str(adjustment.amount),
                    },
                    'invoice_total': str(invoice_total(invoice)),
                    'invoice_paid': str(invoice_paid(invoice)),
                    'invoice_balance': str(invoice_balance(invoice)),
                    'invoice_status': invoice.status,
                    'learner_fee_balance': str(learner_balance),
                }, status=201)

        except Invoice.DoesNotExist:
            return Response({'message': 'Invoice not found.'}, status=404)


class FeeStatementView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, student_id=None):
        role = get_role(request.user)

        if student_id:
            profile = StudentProfile.objects.filter(pk=student_id).first()

            if role == 'PARENT':
                if not request.user.parent_profile.children.filter(
                    pk=student_id
                ).exists():
                    return Response({'message': 'Student not found.'}, status=404)

            elif role == 'STUDENT':
                if getattr(request.user, 'student_profile', None) != profile:
                    return Response({'message': 'Student not found.'}, status=404)

            elif role not in ('ADMIN', 'BURSAR'):
                return Response({'message': 'Forbidden.'}, status=403)
        else:
            profile = getattr(request.user, 'student_profile', None)

        if not profile:
            return Response({'message': 'Student not found.'}, status=404)

        invoices_data = []
        total_invoiced = Decimal('0.00')
        total_paid = Decimal('0.00')
        total_outstanding = Decimal('0.00')

        invoices = Invoice.objects.filter(
            learner=profile
        ).prefetch_related('lines', 'adjustments').order_by('-issued_at')

        for invoice in invoices:
            lines_data = []
            invoice_lines_total = Decimal('0.00')

            for line in invoice.lines.all():
                paid = line_paid(line)
                outstanding = line_balance(line)

                invoice_lines_total += line.amount

                lines_data.append({
                    'id': line.id,
                    'name': line.name,
                    'amount': str(line.amount),
                    'paid': str(paid),
                    'balance': str(outstanding),
                })

            adjustments_data = []
            charges = Decimal('0.00')
            credits = Decimal('0.00')

            for adjustment in invoice.adjustments.all():
                if adjustment.adjustment_type == InvoiceAdjustment.AdjustmentType.CHARGE:
                    charges += adjustment.amount
                else:
                    credits += adjustment.amount

                adjustments_data.append({
                    'id': adjustment.id,
                    'type': adjustment.adjustment_type,
                    'description': adjustment.description,
                    'reason': adjustment.reason,
                    'amount': str(adjustment.amount),
                    'date': adjustment.created_at.isoformat(),
                })

            calculated_total = invoice_total(invoice)
            calculated_paid = invoice_paid(invoice)
            calculated_balance = calculated_total - calculated_paid

            if invoice.status == Invoice.Status.CANCELLED:
                calculated_status = Invoice.Status.CANCELLED
            elif calculated_balance <= 0:
                calculated_status = Invoice.Status.PAID
            elif calculated_paid > 0:
                calculated_status = Invoice.Status.PARTIALLY_PAID
            else:
                calculated_status = Invoice.Status.ISSUED

            if invoice.status != Invoice.Status.CANCELLED:
                total_invoiced += calculated_total
                total_paid += calculated_paid
                total_outstanding += max(calculated_balance, Decimal('0.00'))

            invoices_data.append({
                'id': invoice.id,
                'number': invoice.number,
                'academic_year': invoice.academic_year,
                'term': invoice.term,
                'status': calculated_status,
                'issued_at': invoice.issued_at.isoformat(),
                'items': lines_data,
                'adjustments': adjustments_data,
                'subtotal': str(invoice_lines_total),
                'additional_charges': str(charges),
                'credits': str(credits),
                'total': str(calculated_total),
                'paid': str(calculated_paid),
                'balance': str(max(calculated_balance, Decimal('0.00'))),
            })

        payments = Payment.objects.filter(
            learner=profile
        ).order_by('-created_at')

        payments_data = [{
            'id': payment.id,
            'amount': str(payment.amount),
            'method': payment.method,
            'status': payment.status,
            'phone': payment.phone,
            'reference': payment.reference,
            'receipt_number': payment.mpesa_receipt_number,
            'receipt': (
                payment.receipt.number
                if hasattr(payment, 'receipt')
                else None
            ),
            'transaction_date': (
                payment.transaction_date.isoformat()
                if payment.transaction_date else None
            ),
            'created_at': payment.created_at.isoformat(),
        } for payment in payments]

        entries = LedgerEntry.objects.filter(
            learner=profile
        ).order_by('-date')

        return Response({
            'learner': {
                'id': profile.id,
                'name': profile.user.get_full_name() or profile.user.username,
                'admission_number': profile.admission_number,
                'grade': profile.get_current_grade_display(),
                'stream': profile.stream,
            },
            'total_invoiced': str(total_invoiced),
            'total_paid': str(total_paid),
            'total_outstanding': str(total_outstanding),
            'balance': str(total_outstanding),
            'invoices': invoices_data,
            'payments': payments_data,
            'entries': [{
                'id': entry.id,
                'date': entry.date.isoformat(),
                'kind': entry.kind,
                'amount': str(entry.amount),
                'reference': entry.reference,
            } for entry in entries],
        })



class ManualPaymentRecordView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def post(self, request):
        student_id = request.data.get('student_id')
        admission_number = request.data.get('admission_number')

        if not student_id and not admission_number:
            return Response({
                'message': 'Provide a student ID or admission number.'
            }, status=400)

        try:
            if admission_number:
                learner = StudentProfile.objects.filter(
                    admission_number=admission_number.strip()
                ).first()
            else:
                learner = StudentProfile.objects.filter(pk=student_id).first()
        except (TypeError, ValueError):
            learner = None

        if not learner:
            return Response({'message': 'Student not found.'}, status=404)

        method = str(request.data.get('method', '')).strip().lower()
        allowed_methods = {'cash', 'bank_transfer', 'cheque'}

        if method not in allowed_methods:
            return Response({
                'message': 'Method must be cash, bank_transfer or cheque.'
            }, status=400)

        reference = str(request.data.get('reference') or '').strip()

        if method in {'bank_transfer', 'cheque'} and not reference:
            return Response({
                'message': 'A payment reference is required for bank transfers and cheques.'
            }, status=400)

        if len(reference) > 100:
            return Response({
                'message': 'Payment reference cannot exceed 100 characters.'
            }, status=400)

        try:
            amount = money(request.data.get('amount'))
            if amount <= 0:
                raise FinanceError('Payment amount must be greater than zero.')
        except (FinanceError, InvalidOperation, TypeError, ValueError):
            return Response({
                'message': 'Enter a valid positive amount with no more than two decimal places.'
            }, status=400)

        allocations = request.data.get('allocations')

        if allocations is not None and not isinstance(allocations, list):
            return Response({
                'message': 'Allocations must be provided as a list.'
            }, status=400)

        try:
            with transaction.atomic():
                payment = Payment.objects.create(
                    learner=learner,
                    amount=amount,
                    method=method,
                    reference=reference,
                    status=Payment.Status.CONFIRMED,
                    transaction_date=timezone.now(),
                    recorded_by=request.user,
                )

                receipt = finalize_confirmed_payment(
                    payment,
                    actor=request.user,
                    allocations=allocations,
                )

                learner.refresh_from_db()

                return Response({
                    'message': 'Payment recorded successfully.',
                    'payment_id': payment.id,
                    'receipt_number': receipt.number,
                    'learner': learner.admission_number,
                    'amount': str(payment.amount),
                    'method': payment.method,
                    'reference': payment.reference,
                    'status': payment.status,
                    'fee_balance': str(learner.fee_balance),
                }, status=201)

        except FinanceError as exc:
            return Response({'message': str(exc)}, status=400)
        except IntegrityError:
            return Response({
                'message': 'The payment could not be recorded because of a data conflict.'
            }, status=400)


class PaymentHistoryView(APIView):
    permission_classes = [IsAuthenticated, IsBursar]

    def get(self, request):
        query = str(
            request.query_params.get('q')
            or request.query_params.get('search')
            or ''
        ).strip()
        method = str(request.query_params.get('method') or '').strip()
        status = str(request.query_params.get('status') or '').strip()
        grade = request.query_params.get('grade')
        stream = str(request.query_params.get('stream') or '').strip()
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')

        payments = Payment.objects.select_related(
            'learner__user',
            'receipt',
        )

        if query:
            payments = payments.filter(
                Q(learner__user__first_name__icontains=query)
                | Q(learner__user__last_name__icontains=query)
                | Q(learner__user__username__icontains=query)
                | Q(learner__admission_number__icontains=query)
                | Q(reference__icontains=query)
            )
        if method:
            payments = payments.filter(method=method)
        if status:
            if status not in Payment.Status.values:
                return Response({'message': 'Select a valid payment status.'}, status=400)
            payments = payments.filter(status=status)
        if grade:
            if grade not in GradeLevel.values:
                return Response({'message': 'Select a valid grade level.'}, status=400)
            payments = payments.filter(learner__current_grade=grade)
        if stream:
            payments = payments.filter(learner__stream__iexact=stream)

        try:
            if date_from:
                datetime.strptime(date_from, '%Y-%m-%d')
                payments = payments.filter(created_at__date__gte=date_from)
            if date_to:
                datetime.strptime(date_to, '%Y-%m-%d')
                payments = payments.filter(created_at__date__lte=date_to)
        except ValueError:
            return Response({
                'message': 'Date filters must use YYYY-MM-DD format.'
            }, status=400)

        paginator = FinancePagination()
        page = paginator.paginate_queryset(
            payments.order_by('-created_at'),
            request,
        )
        return paginator.get_paginated_response([
            serialize_payment(payment)
            for payment in page
        ])


def serialize_payment(payment):
    return {
        'id': payment.id,
        'learner_name': (
            payment.learner.user.get_full_name()
            or payment.learner.user.username
        ),
        'admission_number': payment.learner.admission_number,
        'grade': payment.learner.current_grade,
        'grade_name': payment.learner.get_current_grade_display(),
        'stream': payment.learner.stream,
        'amount': str(payment.amount),
        'method': payment.method,
        'reference': payment.reference,
        'status': payment.status,
        'payment_date': (
            payment.transaction_date or payment.created_at
        ).isoformat(),
        'created_at': payment.created_at.isoformat(),
        'receipt_number': (
            payment.receipt.number
            if hasattr(payment, 'receipt')
            else None
        ),
    }


class ReceiptDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, payment_id):
        role = get_role(request.user)
        payment = Payment.objects.filter(
            pk=payment_id,
            status=Payment.Status.CONFIRMED,
        ).select_related(
            'learner__user',
            'receipt',
        ).first()

        if not payment:
            return Response({'message': 'Receipt not found.'}, status=404)

        if role == 'PARENT':
            if not request.user.parent_profile.children.filter(
                pk=payment.learner_id
            ).exists():
                return Response({'message': 'Receipt not found.'}, status=404)
        elif role == 'STUDENT':
            if getattr(request.user, 'student_profile', None) != payment.learner:
                return Response({'message': 'Receipt not found.'}, status=404)
        elif role not in ('ADMIN', 'BURSAR'):
            return Response({'message': 'Forbidden.'}, status=403)

        if not hasattr(payment, 'receipt'):
            return Response({'message': 'Receipt not found.'}, status=404)

        school = SchoolProfile.load()
        allocations = payment.allocations.select_related(
            'invoice_line__invoice',
        ).order_by('allocated_at')

        return Response({
            'receipt_number': payment.receipt.number,
            'school': {
                'name': school.name,
                'short_name': school.short_name,
                'motto': school.motto,
                'address': school.address,
                'phone': school.phone,
                'email': school.email,
            },
            'learner': serialize_learner(payment.learner),
            'amount': str(payment.amount),
            'method': payment.method,
            'reference': payment.reference,
            'payment_date': (
                payment.transaction_date or payment.created_at
            ).isoformat(),
            'allocations': [{
                'invoice_line_id': allocation.invoice_line_id,
                'invoice_number': allocation.invoice_line.invoice.number,
                'item': allocation.invoice_line.name,
                'amount': str(allocation.amount),
            } for allocation in allocations],
        })

class MpesaStkView(APIView):
    permission_classes = [IsAuthenticated, IsParent]

    def post(self, request):
        student_id = request.data.get('student_id')
        profile = request.user.parent_profile.children.filter(
            pk=student_id
        ).first()

        if not profile:
            return Response({'message': 'Student not found.'}, status=404)

        try:
            amount = Decimal(str(request.data.get('amount')))
            if not amount.is_finite() or amount <= 0:
                raise InvalidOperation
        except (InvalidOperation, TypeError, ValueError):
            return Response({'message': 'Valid positive amount is required.'}, status=400)

        phone = (
            request.data.get('phone')
            or request.user.parent_profile.phone
        ).strip()

        payment = Payment.objects.create(
            learner=profile,
            amount=amount,
            method='mpesa_stk',
            status='pending',
            phone=phone,
            checkout_request_id=f'DEV-{profile.id}-{uuid.uuid4().hex}',
        )

        return Response({
            'message': 'Development payment request created. No M-Pesa transaction has been initiated.',
            'checkout_request_id': payment.checkout_request_id,
        })


class MpesaCallbackView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        payload = request.data
        callback = payload.get('Body', {}).get('stkCallback', {})
        checkout_id = callback.get('CheckoutRequestID')

        if not checkout_id:
            return Response({
                'ResultCode': 1,
                'ResultDesc': 'Missing checkout request ID',
            })

        with transaction.atomic():
            callback_record, created = MpesaTransaction.objects.get_or_create(
                checkout_request_id=checkout_id,
                defaults={'payload': payload},
            )

            if not created and callback_record.processed_at:
                return Response({
                    'ResultCode': 0,
                    'ResultDesc': 'Already processed',
                })

            payment = Payment.objects.select_for_update().filter(
                checkout_request_id=checkout_id
            ).first()

            if not payment:
                return Response({
                    'ResultCode': 1,
                    'ResultDesc': 'Unknown transaction',
                })

            if payment.status != 'pending':
                callback_record.processed_at = timezone.now()
                callback_record.save(update_fields=['processed_at'])
                return Response({
                    'ResultCode': 0,
                    'ResultDesc': 'Transaction already handled',
                })

            if callback.get('ResultCode') != 0:
                payment.status = 'failed'
                payment.save(update_fields=['status'])
                callback_record.processed_at = timezone.now()
                callback_record.save(update_fields=['processed_at'])
                return Response({
                    'ResultCode': 0,
                    'ResultDesc': 'Accepted',
                })

            metadata = callback.get('CallbackMetadata', {}).get('Item', [])
            receipt_number = None
            amount = None

            for item in metadata:
                if item.get('Name') == 'MpesaReceiptNumber':
                    receipt_number = item.get('Value')
                elif item.get('Name') == 'Amount':
                    try:
                        amount = Decimal(str(item.get('Value')))
                    except (InvalidOperation, TypeError, ValueError):
                        amount = None

            if (
                not receipt_number
                or amount is None
                or amount != payment.amount
                or Payment.objects.filter(
                    mpesa_receipt_number=receipt_number
                ).exists()
            ):
                payment.status = 'failed'
                payment.save(update_fields=['status'])
                callback_record.processed_at = timezone.now()
                callback_record.save(update_fields=['processed_at'])
                return Response({
                    'ResultCode': 1,
                    'ResultDesc': 'Invalid or duplicate payment details',
                })

            payment.status = 'confirmed'
            payment.mpesa_receipt_number = receipt_number
            payment.reference = receipt_number
            payment.save(update_fields=[
                'status',
                'mpesa_receipt_number',
                'reference',
            ])

            finalize_confirmed_payment(payment)

            callback_record.processed_at = timezone.now()
            callback_record.save(update_fields=['processed_at'])

        return Response({
            'ResultCode': 0,
            'ResultDesc': 'Accepted',
        })
