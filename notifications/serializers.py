# notifications/serializers.py
from rest_framework import serializers
from .models import Notification
from events.models import Event
from django.contrib.auth import get_user_model

User = get_user_model()

class NotificationSerializer(serializers.ModelSerializer):
    """Serializer pour les notifications SYSTÈME uniquement (pas les messages privés)"""
    
    # Champs optionnels pour flexibilité
    sender = serializers.IntegerField(source="sender.id", read_only=True, allow_null=True)
    event_id = serializers.IntegerField(source="event.id", read_only=True, allow_null=True)

    class Meta:
        model = Notification
        fields = [
            'id', 'titre', 'message', 'type',
            'user', 'sender', 'event_id',
            'related_id', 'date_creation', 'est_lue'
        ]
        read_only_fields = ['id', 'user', 'date_creation']
    
    def validate_type(self, value):
        """
        ✅ Valide le type de notification SYSTÈME uniquement
        ❌ 'message_new' et 'comment_reply' ne sont PLUS des types valides
        Ces types doivent être gérés par le système de messagerie privée
        """
        # ✅ Types autorisés pour notifications système
        allowed = [
            'inscription_pending',      # Nouvelle inscription à valider
            'inscription_approved',     # Inscription validée
            'inscription_rejected',     # Inscription rejetée
            'payment_confirmed',        # Paiement confirmé
            'event_updated',           # Événement modifié
            'event_cancelled',         # Événement annulé
            'ticket_reminder',         # Rappel événement proche
        ]
        
        if value not in allowed:
            raise serializers.ValidationError(
                f"Type invalide pour notification système. Choisis parmi : {', '.join(allowed)}"
            )
        return value
    
    def validate(self, data):
        """Validation globale : titre/message non vides"""
        if not data.get('titre'):
            raise serializers.ValidationError("Le titre est obligatoire.")
        if not data.get('message'):
            raise serializers.ValidationError("Le message est obligatoire.")
        return data


class NotificationListSerializer(NotificationSerializer):
    """Serializer pour liste des notifications avec infos supplémentaires"""
    user_nom = serializers.CharField(source='user.username', read_only=True)
    event_titre = serializers.CharField(source='event.titre', read_only=True, allow_null=True)
    sender_nom = serializers.CharField(source='sender.username', read_only=True, allow_null=True)
    
    class Meta(NotificationSerializer.Meta):
        fields = NotificationSerializer.Meta.fields + ['user_nom', 'event_titre', 'sender_nom']