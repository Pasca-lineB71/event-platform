# events/views.py
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from .models import Event, Category
from registrations.models import Registration
from payments.models import Payment  
from django.db.models import Count, Sum, Q
from .serializers import (
    EventSerializer, 
    EventListSerializer, 
    EventDetailSerializer,  # 🆕 Ajouté
    CategorySerializer
)


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet pour les catégories (lecture seule)"""
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]


class EventViewSet(viewsets.ModelViewSet):
    """ViewSet pour gérer les événements"""
    queryset = Event.objects.select_related('organisateur', 'category').prefetch_related('tickets').all()  # 🔥 Ajout de prefetch_related
    serializer_class = EventSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'statut', 'organisateur']
    search_fields = ['titre', 'description', 'lieu']
    ordering_fields = ['date_debut', 'date_creation']
    ordering = ['-date_debut']
    
    def get_permissions(self):
        """Permissions : lecture publique, écriture authentifiée"""
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [IsAuthenticated()]
    
    def get_serializer_class(self):
        """Choisir le bon serializer selon l'action"""
        if self.action == 'list':
            return EventListSerializer
        elif self.action == 'retrieve':
            return EventDetailSerializer  # 🎯 Utilise le serializer avec statistiques
        return EventSerializer
    
    def get_queryset(self):
        """Filtrer les événements publiés pour le public"""
        queryset = super().get_queryset()
        if self.action == 'list' and not self.request.user.is_authenticated:
            return queryset.filter(est_publie=True, statut='published')
        return queryset
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def mes_evenements(self, request):
        """Obtenir les événements organisés par l'utilisateur connecté"""
        events = self.get_queryset().filter(organisateur=request.user)
        serializer = self.get_serializer(events, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated], url_path="organized")
    def organized(self, request):
        """Retourne les événements créés par l'utilisateur"""
        events = Event.objects.filter(organisateur=request.user)
        serializer = self.get_serializer(events, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def publier(self, request, pk=None):
        """Publier un événement"""
        event = self.get_object()
        if event.organisateur != request.user:
            return Response(
                {"error": "Vous n'êtes pas l'organisateur de cet événement."},
                status=status.HTTP_403_FORBIDDEN
            )
        event.est_publie = True
        event.statut = 'published'
        event.save()
        serializer = self.get_serializer(event)
        return Response(serializer.data)

    # 🆕 NOUVEAU : Endpoint dédié pour les statistiques des billets
    @action(detail=True, methods=['get'], url_path='ticket-statistics')
    def ticket_statistics(self, request, pk=None):
        """
        Récupère uniquement les statistiques des billets d'un événement
        GET /api/events/{id}/ticket-statistics/
        """
        event = self.get_object()
        statistics = event.get_ticket_statistics()
        return Response(statistics, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def statistiques_organisateur(self, request):
        """
        Statistiques pour l'organisateur
        Nombre d'événements, inscriptions, revenus
        """
        if not request.user.is_authenticated or not hasattr(request.user, 'est_organisateur') or not request.user.est_organisateur:
            return Response(
                {"error": "Vous devez être organisateur."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        events = Event.objects.filter(organisateur=request.user)
        
        stats = {
            "total_evenements": events.count(),
            "evenements_publies": events.filter(est_publie=True).count(),
            "evenements_termines": events.filter(statut='completed').count(),
            "total_inscriptions": Registration.objects.filter(event__organisateur=request.user).count(),
            "inscriptions_confirmees": Registration.objects.filter(
                event__organisateur=request.user,
                statut='confirmed'
            ).count(),
            "revenus_totaux": Payment.objects.filter(
                registration__event__organisateur=request.user,
                statut='completed'
            ).aggregate(total=Sum('montant'))['total'] or 0
        }
        return Response(stats)