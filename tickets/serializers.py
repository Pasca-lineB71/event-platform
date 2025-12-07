# tickets/serializers.py
from rest_framework import serializers
from .models import Ticket

class TicketSerializer(serializers.ModelSerializer):
    """Serializer pour les billets"""
    event_titre = serializers.CharField(source='event.titre', read_only=True)
    disponible = serializers.BooleanField(read_only=True)
    est_gratuit = serializers.BooleanField(read_only=True)

    # ➕ CE QUE TU DOIS AJOUTER : calcul du restant
    restant = serializers.SerializerMethodField()

    def get_restant(self, obj):
        return obj.quantite_disponible - obj.quantite_vendue
    
    class Meta:
        model = Ticket
        fields = [
            'id', 'event', 'event_titre', 'nom_type', 'prix', 
            'quantite_disponible', 'quantite_vendue', 'restant',  # <--- ajouté ici
            'description', 'date_limite_vente', 'disponible', 'est_gratuit'
        ]
        read_only_fields = ['id', 'quantite_vendue', 'restant']
