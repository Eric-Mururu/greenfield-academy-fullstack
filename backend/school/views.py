from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import NewsletterSubscriber, ContactMessage, AdmissionApplication
from .serializers import (
    NewsletterSubscriberSerializer,
    ContactMessageSerializer,
    AdmissionApplicationSerializer,
)


class NewsletterSubscribeView(APIView):
    def post(self, request):
        serializer = NewsletterSubscriberSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    "message": "Subscribed to the Greenfield Academy newsletter.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )
        return Response(
            {
                "message": "Could not subscribe.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class ContactMessageCreateView(APIView):
    def post(self, request):
        serializer = ContactMessageSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    "message": "Your message has been received.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )
        return Response(
            {
                "message": "Please check the form fields.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class AdmissionApplicationCreateView(APIView):
    def post(self, request):
        serializer = AdmissionApplicationSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    "message": "Admission application submitted successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )
        return Response(
            {
                "message": "Please check the application fields.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )