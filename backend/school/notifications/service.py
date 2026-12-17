from django.conf import settings

from ..models import SmsLog
from .providers import get_provider


def mask_phone(phone):
    if len(phone) <= 7:
        return '*' * len(phone)
    return phone[:4] + '*' * (len(phone) - 7) + phone[-3:]


def normalize_phone(phone):
    phone = ''.join(ch for ch in (phone or '').strip() if ch.isdigit() or ch == '+')
    if phone.startswith('+254') and len(phone) == 13:
        return phone
    if phone.startswith('254') and len(phone) == 12:
        return '+' + phone
    if phone.startswith('07') and len(phone) == 10:
        return '+254' + phone[1:]
    if phone.startswith('01') and len(phone) == 10:
        return '+254' + phone[1:]
    raise ValueError('Invalid Kenyan phone number')


def send_sms(to, message, template='custom', learner=None, parent=None):
    try:
        normalized = normalize_phone(to)
    except ValueError as exc:
        return SmsLog.objects.create(
            to=mask_phone(to),
            message=message,
            template=template,
            status='failed',
            error=str(exc),
            learner=learner,
            parent=parent,
        )
    result = get_provider().send(normalized, message)
    return SmsLog.objects.create(
        to=mask_phone(normalized),
        message=message,
        template=template,
        status='sent' if result.sent else 'failed',
        provider_message_id=result.provider_message_id,
        error=result.error,
        learner=learner,
        parent=parent,
    )
