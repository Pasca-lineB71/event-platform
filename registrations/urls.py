# registrations/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RegistrationViewSet

router = DefaultRouter()
router.register(r'', RegistrationViewSet, basename='registration')  # ✅ ICI EST LA CORRECTION

urlpatterns = [
    path('', include(router.urls)),
]
