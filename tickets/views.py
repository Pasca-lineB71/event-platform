# tickets/views.py
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Ticket
from .serializers import TicketSerializer
from notifications.utils import envoyer_notification   # ⚠ À créer plus tard

class TicketViewSet(viewsets.ModelViewSet):
    """ViewSet standard CRUD pour les tickets"""
    queryset = Ticket.objects.select_related('event').all()
    serializer_class = TicketSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['event']
    
    def get_queryset(self):
        """Filtrer par événement si spécifié"""
        queryset = super().get_queryset()
        event_id = self.request.query_params.get('event')
        if event_id:
            queryset = queryset.filter(event_id=event_id)
        return queryset


# ===============================
#      🔥 ENDPOINT : Achat billet
# ===============================
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def acheter_ticket(request, ticket_id):
    try:
        ticket = Ticket.objects.get(id=ticket_id)
    except Ticket.DoesNotExist:
        return Response({"message": "Billet introuvable"}, status=404)

    # Vérifier disponibilité
    if ticket.quantite_vendue >= ticket.quantite_disponible:
        return Response({"message": "Billet épuisé"}, status=400)

    # Décrémentation stock 🔥
    ticket.quantite_vendue += 1
    ticket.save()

    # Si le stock est épuisé → notifie l'organisateur
    if ticket.quantite_vendue == ticket.quantite_disponible:
        envoyer_notification(
            user=ticket.event.organisateur,
            titre="Billet épuisé",
            message=f"Les billets '{ticket.nom_type}' de l'évènement {ticket.event.titre} sont terminés."
        )

    return Response({
        "message": "Achat validé 🎉",
        "stock_restant": ticket.quantite_disponible - ticket.quantite_vendue
    }, status=200)



# =======================================
#     🔥 ENDPOINT : Ajout de stock billet
# =======================================
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def ajouter_stock(request, ticket_id):
    try:
        ticket = Ticket.objects.get(id=ticket_id)
    except Ticket.DoesNotExist:
        return Response({"message": "Billet introuvable"}, status=404)

    quantite = request.data.get("quantite")
    if not quantite or int(quantite) < 1:
        return Response({"message": "Quantité invalide"}, status=400)

    ticket.quantite_disponible += int(quantite)
    ticket.save()

    return Response({"message": "Stock mis à jour avec succès 🔥"}, status=200)
