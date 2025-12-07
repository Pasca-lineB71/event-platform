# notifications/views.py
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from .models import Notification
from .serializers import NotificationSerializer, NotificationListSerializer
from events.models import Event
from django.contrib.auth import get_user_model
from django.db.models import Count

User = get_user_model()

class NotificationViewSet(viewsets.ModelViewSet):

    """
    ViewSet pour gérer les notifications SYSTÈME uniquement
    ❌ Les messages privés sont gérés par DirectMessageViewSet
    """
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """
        ✅ Retourne uniquement les notifications système de l'utilisateur
        ✅ Exclut automatiquement les types de messages privés (au cas où)
        """
        return self.queryset.filter(
            user=self.request.user
        ).exclude(
            # ✅ Sécurité supplémentaire : exclure les anciens types si présents en DB
            type__in=['message_new', 'comment_reply']
        ).select_related(
            'sender', 'event'
        ).order_by('-date_creation')
    
    def get_serializer_class(self):
        """Utilise ListSerializer pour les actions liste"""
        if self.action in ['list', 'non_lues']:
            return NotificationListSerializer
        return NotificationSerializer
    
    @action(detail=False, methods=['get'])
    def non_lues(self, request):
        """
        Obtenir les notifications système non lues
        GET /api/notifications/non_lues/
        """
        notifications = self.get_queryset().filter(est_lue=False)
        serializer = self.get_serializer(notifications, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """
        ✅ Compte UNIQUEMENT les notifications système non lues
        GET /api/notifications/unread_count/
        """
        count = self.get_queryset().filter(est_lue=False).count()
        return Response({"count": count})
    
    @action(detail=True, methods=['post'])
    def marquer_lue(self, request, pk=None):
        """
        Marquer une notification comme lue
        POST /api/notifications/{id}/marquer_lue/
        """
        notification = get_object_or_404(self.get_queryset(), pk=pk)
        
        if notification.est_lue:
            return Response(
                {'message': 'Cette notification est déjà lue.'},
                status=status.HTTP_200_OK
            )
        
        notification.est_lue = True
        notification.save(update_fields=['est_lue'])
        
        serializer = self.get_serializer(notification)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def marquer_toutes_lues(self, request):
        """
        Marquer toutes les notifications système comme lues
        POST /api/notifications/marquer_toutes_lues/
        """
        updated = self.get_queryset().filter(est_lue=False).update(est_lue=True)
        return Response({
            "message": f"{updated} notification(s) marquée(s) comme lue(s)."
        })
    
    @action(detail=False, methods=['get'])
    def by_type(self, request):
        """
        Filtrer les notifications par type
        GET /api/notifications/by_type/?type=inscription_pending
        """
        notification_type = request.query_params.get('type')
        
        if not notification_type:
            return Response(
                {'error': 'Paramètre "type" requis'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # ✅ Vérifier que c'est un type système valide
        valid_types = dict(Notification.TYPE_CHOICES).keys()
        if notification_type not in valid_types:
            return Response(
                {'error': f'Type invalide. Types valides : {", ".join(valid_types)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        notifications = self.get_queryset().filter(type=notification_type)
        serializer = NotificationListSerializer(notifications, many=True)
        
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def create_for_organizer(self, request):
        """
        ✅ Crée une notification pour l'organisateur d'un événement
        (Appelé depuis backend lors d'une inscription)
        POST /api/notifications/create_for_organizer/
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        event_id = request.data.get('event_id')
        if not event_id:
            return Response(
                {'error': 'event_id obligatoire.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        event = get_object_or_404(Event, id=event_id)
        organizer = event.creator
        
        if not organizer:
            return Response(
                {'error': "Aucun organisateur pour cet événement."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # ✅ Éviter l'auto-notification si l'organisateur s'inscrit
        if organizer.id == request.user.id:
            return Response({'message': 'Pas de notification pour auto-inscription.'})
        
        # ✅ Créer la notification
        notification = Notification.objects.create(
            user=organizer,
            sender=request.user,
            event=event,
            titre=serializer.validated_data.get('titre'),
            message=serializer.validated_data.get('message'),
            type=serializer.validated_data.get('type', 'inscription_pending'),
            related_id=serializer.validated_data.get('related_id')
        )
        
        output_serializer = self.get_serializer(notification)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)