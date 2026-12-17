from django.http import JsonResponse


class PasswordChangeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith('/api/'):
            allowed = (
                '/api/auth/me/',
                '/api/auth/logout/',
                '/api/auth/change-password/',
                '/api/auth/login/',
            )
            user = getattr(request, 'user', None)
            security = getattr(user, 'security', None) if user else None
            if user and user.is_authenticated and security and security.must_change_password:
                if request.path not in allowed:
                    return JsonResponse(
                        {'message': 'Password change required.', 'code': 'password_change_required'},
                        status=403,
                    )
        return self.get_response(request)
