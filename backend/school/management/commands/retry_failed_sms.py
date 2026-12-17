from django.core.management.base import BaseCommand

from ...models import SmsLog
from ...notifications.service import send_sms


class Command(BaseCommand):
    help = 'Retry failed SMS log entries'

    def handle(self, *args, **options):
        count = 0
        for log in SmsLog.objects.filter(status='failed'):
            send_sms(log.to.replace('*', ''), log.message, template=log.template)
            count += 1
        self.stdout.write(self.style.SUCCESS(f'Retried {count} SMS log(s).'))
