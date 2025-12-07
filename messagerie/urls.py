from django.urls import path, include
from rest_framework.routers import DefaultRouter
from messagerie.views import MessageViewSet

router = DefaultRouter()
router.register(r'', MessageViewSet, basename='message')

urlpatterns = [
    path('', include(router.urls)),
    # Appel de l'action du ViewSet (PAS d'import direct)
    path('unread_count/', MessageViewSet.as_view({'get': 'unread_count'}), name="unread_count"),
]
