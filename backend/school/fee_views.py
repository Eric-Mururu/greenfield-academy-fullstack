from decimal import Decimal, InvalidOperation
import uuid

from django.db import IntegrityError, transaction
from rest_framework.permissions import AllowAny, IsAuthenticated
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
    StudentProfile,
    GradeLevel,
    TermChoice,
)
from .permissions import IsParent, IsBursar, get_role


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

        if not item.is_active:
            return Response({'message': 'This fee item is inactive.'}, status=400)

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
            invoice_paid = Decimal('0.00')

            for line in invoice.lines.all():
                paid = sum(
                    (
                        allocation.amount
                        for allocation in line.allocations.filter(
                            payment__status=Payment.Status.CONFIRMED
                        )
                    ),
                    Decimal('0.00'),
                )

                outstanding = line.amount - paid
                invoice_lines_total += line.amount
                invoice_paid += paid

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

            invoice_total = invoice_lines_total + charges - credits
            invoice_balance = invoice_total - invoice_paid

            if invoice_balance <= 0:
                calculated_status = Invoice.Status.PAID
            elif invoice_paid > 0:
                calculated_status = Invoice.Status.PARTIALLY_PAID
            else:
                calculated_status = Invoice.Status.ISSUED

            total_invoiced += invoice_total
            total_paid += invoice_paid
            total_outstanding += invoice_balance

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
                'total': str(invoice_total),
                'paid': str(invoice_paid),
                'balance': str(invoice_balance),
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
                callback_record.processed_at = callback_record.processed_at or payment.created_at
                callback_record.save(update_fields=['processed_at'])
                return Response({
                    'ResultCode': 0,
                    'ResultDesc': 'Transaction already handled',
                })

            if callback.get('ResultCode') != 0:
                payment.status = 'failed'
                payment.save(update_fields=['status'])
                callback_record.processed_at = payment.created_at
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
                callback_record.processed_at = payment.created_at
                callback_record.save(update_fields=['processed_at'])
                return Response({
                    'ResultCode': 1,
                    'ResultDesc': 'Invalid or duplicate payment details',
                })

            payment.status = 'confirmed'
            payment.mpesa_receipt_number = receipt_number
            payment.save(update_fields=[
                'status',
                'mpesa_receipt_number',
            ])

            LedgerEntry.objects.create(
                learner=payment.learner,
                kind='payment',
                amount=-payment.amount,
                reference=f'M-Pesa {receipt_number}',
            )

            callback_record.processed_at = payment.created_at
            callback_record.save(update_fields=['processed_at'])

        return Response({
            'ResultCode': 0,
            'ResultDesc': 'Accepted',
        })
