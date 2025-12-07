# payments/serializers.py
from rest_framework import serializers
from .models import Payment

class PaymentSerializer(serializers.ModelSerializer):
    """Serializer pour les paiements"""
    registration_id = serializers.IntegerField(source='registration.id', read_only=True)
    ticket_nom = serializers.CharField(source='ticket.nom_type', read_only=True)
    
    class Meta:
        model = Payment
        fields = [
            'id', 'registration', 'registration_id', 'ticket', 'ticket_nom',
            'montant', 'methode_paiement', 'date_paiement', 'statut', 'transaction_id'
        ]
        read_only_fields = ['id', 'date_paiement', 'transaction_id']