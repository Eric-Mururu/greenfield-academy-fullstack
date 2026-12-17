import os

from . import ProviderResult


class ConsoleProvider:
    def send(self, to, message):
        print(f"[SMS] to={to} message={message}")
        return ProviderResult(True, provider_message_id='console')


class AfricaTalkingProvider:
    def send(self, to, message):
        try:
            import africastalking
        except ImportError:
            return ProviderResult(False, error='Africa Talking package is not installed')
        africastalking.initialize(
            os.getenv('AT_USERNAME', ''),
            os.getenv('AT_API_KEY', ''),
        )
        sms = africastalking.SMS
        sender = os.getenv('AT_SENDER_ID') or None
        kwargs = {'sender_id': sender} if sender else {}
        response = sms.send(message, [to], **kwargs)
        recipient = response.get('SMSMessageData', {}).get('Recipients', [{}])[0]
        if recipient.get('status') == 'Success':
            return ProviderResult(True, provider_message_id=recipient.get('messageId', ''))
        return ProviderResult(False, error=str(recipient.get('status')))


def get_provider():
    if os.getenv('SMS_BACKEND', 'console').lower() == 'africastalking':
        return AfricaTalkingProvider()
    return ConsoleProvider()
