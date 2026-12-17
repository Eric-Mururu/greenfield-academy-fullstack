from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ParentProfile, SmsLog
from .notifications.service import send_sms
from .permissions import IsSchoolAdmin


class SmsView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        return Response({'logs': [{
            'id': row.id,
            'to': row.to,
            'message': row.message,
            'template': row.template,
            'status': row.status,
            'created_at': row.created_at,
        } for row in SmsLog.objects.order_by('-created_at')[:100]]})

    def post(self, request):
        message = (request.data.get('message') or '').strip()
        if not message:
            return Response({'message': 'message is required.'}, status=400)
        parents = ParentProfile.objects.filter(sms_opt_in=True).select_related('user')
        target = request.data.get('target')
        if target == 'class':
            grade = request.data.get('grade_level')
            stream = request.data.get('stream')
            parents = parents.filter(children__current_grade=grade, children__stream__iexact=stream).distinct()
        elif target == 'grade':
            parents = parents.filter(children__current_grade=request.data.get('grade_level')).distinct()
        sent = 0
        for parent in parents:
            send_sms(parent.phone, message, template='announcement', parent=parent)
            sent += 1
        return Response({'message': f'Message queued for {sent} parent(s).', 'recipient_count': sent})
