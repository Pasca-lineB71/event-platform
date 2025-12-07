# messages/serializers.py
from rest_framework import serializers
from messagerie.models import Message

class MessageSerializer(serializers.ModelSerializer):
    """Serializer pour les messages"""
    expediteur_nom = serializers.CharField(source='expediteur.get_full_name', read_only=True)
    destinataire_nom = serializers.CharField(source='destinataire.get_full_name', read_only=True)
    
    class Meta:
        model = Message
        fields = [
            'id', 'expediteur', 'expediteur_nom', 'destinataire', 
            'destinataire_nom', 'contenu', 'date_envoi', 'est_lu'
        ]
        read_only_fields = ['id', 'expediteur', 'date_envoi']
    
    def create(self, validated_data):
        validated_data['expediteur'] = self.context['request'].user
        return super().create(validated_data)