from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

from school.models import (
    AuditLog,
    Invoice,
    InvoiceAdjustment,
    LedgerEntry,
    Payment,
    PaymentAllocation,
    Receipt,
    StudentProfile,
)


CENT = Decimal('0.01')
ZERO = Decimal('0.00')


class FinanceError(Exception):
    pass


def money(value):
    try:
        raw_amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise FinanceError('Invalid monetary amount.')

    if not raw_amount.is_finite():
        raise FinanceError('Invalid monetary amount.')

    if raw_amount != raw_amount.quantize(CENT):
        raise FinanceError('Amounts cannot have more than two decimal places.')

    return raw_amount.quantize(CENT)


def invoice_total(invoice):
    lines_total = sum(
        (line.amount for line in invoice.lines.all()),
        ZERO,
    )

    charge_adjustments = sum(
        (
            adjustment.amount
            for adjustment in invoice.adjustments.all()
            if adjustment.adjustment_type == InvoiceAdjustment.AdjustmentType.CHARGE
            and adjustment.invoice_line_id is None
        ),
        ZERO,
    )

    credits = sum(
        (
            adjustment.amount
            for adjustment in invoice.adjustments.all()
            if adjustment.adjustment_type == InvoiceAdjustment.AdjustmentType.CREDIT
        ),
        ZERO,
    )

    return lines_total + charge_adjustments - credits


def line_paid(line):
    return sum(
        (
            allocation.amount
            for allocation in line.allocations.filter(
                payment__status=Payment.Status.CONFIRMED
            )
        ),
        ZERO,
    )


def line_credit(line):
    """Calculate the credit applied to this line in allocation-priority order."""
    invoice = line.invoice
    remaining_credit = sum(
        (
            adjustment.amount
            for adjustment in invoice.adjustments.all()
            if adjustment.adjustment_type == InvoiceAdjustment.AdjustmentType.CREDIT
        ),
        ZERO,
    )

    ordered_lines = sorted(
        invoice.lines.all(),
        key=lambda item: (item.allocation_priority, item.id),
    )

    for invoice_line in ordered_lines:
        outstanding = max(
            invoice_line.amount - line_paid(invoice_line),
            ZERO,
        )
        applied = min(remaining_credit, outstanding)
        remaining_credit -= applied

        if invoice_line.id == line.id:
            return applied

    return ZERO


def line_balance(line):
    return max(
        line.amount - line_paid(line) - line_credit(line),
        ZERO,
    )


def invoice_paid(invoice):
    return sum(
        (line_paid(line) for line in invoice.lines.all()),
        ZERO,
    )


def invoice_balance(invoice):
    return invoice_total(invoice) - invoice_paid(invoice)


def sync_invoice_status(invoice):
    if invoice.status == Invoice.Status.CANCELLED:
        return

    paid = invoice_paid(invoice)
    balance = invoice_balance(invoice)

    if balance <= ZERO:
        invoice.status = Invoice.Status.PAID
    elif paid > ZERO:
        invoice.status = Invoice.Status.PARTIALLY_PAID
    else:
        invoice.status = Invoice.Status.ISSUED

    invoice.save(update_fields=['status'])


def sync_learner_balance(learner):
    outstanding = ZERO

    invoices = Invoice.objects.filter(
        learner=learner,
    ).exclude(status=Invoice.Status.CANCELLED).prefetch_related(
        'lines__allocations',
        'adjustments',
    )

    for invoice in invoices:
        outstanding += max(invoice_balance(invoice), ZERO)

    learner.fee_balance = outstanding
    learner.save(update_fields=['fee_balance'])

    return learner.fee_balance


@transaction.atomic
def allocate_payment(payment, allocations=None):
    """
    Allocate a confirmed payment to outstanding invoice lines.

    allocations:
        None: automatic allocation by fee-item priority.
        List of {'invoice_line_id': int, 'amount': decimal}:
        explicit allocation.
    """
    if payment.status != Payment.Status.CONFIRMED:
        raise FinanceError('Only confirmed payments can be allocated.')

    if payment.allocations.exists():
        raise FinanceError('This payment has already been allocated.')

    remaining_payment = money(payment.amount)

    if remaining_payment <= ZERO:
        raise FinanceError('Payment amount must be positive.')

    invoices = Invoice.objects.select_for_update().filter(
        learner=payment.learner,
    ).exclude(
        status=Invoice.Status.CANCELLED,
    ).prefetch_related(
        'lines__fee_item',
        'lines__allocations',
        'adjustments',
    ).order_by('academic_year', 'term', 'issued_at')

    available_lines = []

    for invoice in invoices:
        for line in invoice.lines.all():
            outstanding = line_balance(line)
            if outstanding > ZERO:
                priority = line.allocation_priority
                available_lines.append((priority, invoice.issued_at, line, outstanding))

    available_lines.sort(key=lambda item: (item[0], item[1], item[2].id))

    if not available_lines:
        raise FinanceError('This learner has no outstanding invoice items.')

    planned = []

    if allocations is None:
        for _, _, line, outstanding in available_lines:
            if remaining_payment <= ZERO:
                break

            amount = min(remaining_payment, outstanding)
            planned.append((line, amount))
            remaining_payment -= amount
    else:
        if not isinstance(allocations, list) or not allocations:
            raise FinanceError('Provide at least one valid allocation.')

        available_by_id = {
            line.id: (line, outstanding)
            for _, _, line, outstanding in available_lines
        }

        seen = set()
        requested_total = ZERO

        for item in allocations:
            try:
                line_id = int(item['invoice_line_id'])
                amount = money(item['amount'])
            except (KeyError, TypeError, ValueError):
                raise FinanceError('Each allocation needs an invoice_line_id and amount.')

            if line_id in seen:
                raise FinanceError('An invoice item can only appear once per payment.')

            seen.add(line_id)

            if line_id not in available_by_id:
                raise FinanceError('An invoice item is not outstanding for this learner.')

            line, outstanding = available_by_id[line_id]

            if amount <= ZERO:
                raise FinanceError('Allocation amounts must be positive.')

            if amount > outstanding:
                raise FinanceError(f'Allocation exceeds the balance for {line.name}.')

            planned.append((line, amount))
            requested_total += amount

        if requested_total != money(payment.amount):
            raise FinanceError('Allocation total must equal the payment amount.')

        remaining_payment = ZERO

    if remaining_payment > ZERO:
        raise FinanceError(
            'Payment exceeds the learner’s outstanding invoice balance.'
        )

    for line, amount in planned:
        PaymentAllocation.objects.create(
            payment=payment,
            invoice_line=line,
            amount=amount,
        )

    affected_invoices = {
        line.invoice_id: line.invoice
        for line, _ in planned
    }

    for invoice in affected_invoices.values():
        sync_invoice_status(invoice)

    sync_learner_balance(payment.learner)

    return planned


@transaction.atomic
def finalize_confirmed_payment(payment, actor=None, allocations=None):
    """
    Create allocations, receipt, ledger entry and audit record
    for a confirmed payment. Safe to call only once per payment.
    """
    payment = Payment.objects.select_for_update().get(pk=payment.pk)

    if payment.status != Payment.Status.CONFIRMED:
        raise FinanceError('Payment must be confirmed before finalization.')

    if payment.allocations.exists() or hasattr(payment, 'receipt'):
        raise FinanceError('This payment has already been finalized.')

    planned = allocate_payment(payment, allocations=allocations)

    receipt_number = f'GFA-RCP-{payment.pk:08d}'

    receipt = Receipt.objects.create(
        payment=payment,
        number=receipt_number,
    )

    LedgerEntry.objects.create(
        learner=payment.learner,
        kind='payment',
        amount=-payment.amount,
        reference=f'{payment.method} {receipt.number}',
        created_by=actor,
    )

    AuditLog.objects.create(
        actor=actor,
        action='payment_confirmed',
        target_type='Payment',
        target_id=str(payment.pk),
        details={
            'receipt_number': receipt.number,
            'amount': str(payment.amount),
            'method': payment.method,
            'allocations': [
                {
                    'invoice_line_id': line.id,
                    'item': line.name,
                    'amount': str(amount),
                }
                for line, amount in planned
            ],
        },
    )

    return receipt
