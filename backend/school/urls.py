from django.urls import path
from .views import (
    NewsletterSubscribeView,
    ContactMessageCreateView,
    AdmissionApplicationCreateView,
)

urlpatterns = [
    path('newsletter/', NewsletterSubscribeView.as_view(), name='newsletter-subscribe'),
    path('contact/', ContactMessageCreateView.as_view(), name='contact-create'),
    path('applications/', AdmissionApplicationCreateView.as_view(), name='application-create'),
]