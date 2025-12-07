# photos/views.py
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import Photo
from .serializers import PhotoSerializer

class PhotoViewSet(viewsets.ModelViewSet):
    """ViewSet pour gérer les photos"""
    queryset = Photo.objects.select_related('user', 'event').all()
    serializer_class = PhotoSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['event']
    
    def get_queryset(self):
        """Filtrer par événement"""
        queryset = super().get_queryset()
        event_id = self.request.query_params.get('event')
        if event_id:
            queryset = queryset.filter(event_id=event_id)
        return queryset