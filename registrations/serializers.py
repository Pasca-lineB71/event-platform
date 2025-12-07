# registrations/serializers.py
from rest_framework import serializers
from .models import Registration
from events.models import Event
from tickets.models import Ticket
from django.contrib.auth import get_user_model
from notifications.utils import send_notification
import logging

User = get_user_model()
logger = logging.getLogger(__name__)


class RegistrationSerializer(serializers.ModelSerializer):
    """Serializer pour les inscriptions aux événements"""
    
    # Champs en lecture seule pour affichage
    user_username = serializers.CharField(source='user.username', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)
    event_titre = serializers.CharField(source='event.titre', read_only=True)
    ticket_nom = serializers.CharField(source='ticket.nom_type', read_only=True)
    ticket_prix = serializers.DecimalField(
        source='ticket.prix', 
        max_digits=10, 
        decimal_places=2, 
        read_only=True
    )
    
    class Meta:
        model = Registration
        fields = [
            'id', 'user', 'event', 'ticket',
            'date_inscription', 'statut', 'code_qr', 'a_participe',
            'user_username', 'user_email', 'event_titre',
            'ticket_nom', 'ticket_prix'
        ]
        read_only_fields = ['id', 'user', 'date_inscription', 'code_qr', 'statut']
    
    def validate(self, data):
        """
        ✅ Validation complète avant création de l'inscription
        """
        request = self.context.get('request')
        user = request.user if request else None
        event = data.get('event')
        ticket = data.get('ticket')
        
        # ✅ 1. Vérifier inscription ACTIVE uniquement (pending ou confirmed)
        if user and event:
            existing = Registration.objects.filter(
                user=user, 
                event=event,
                statut__in=['pending', 'confirmed']  # ← Seulement les inscriptions actives
            ).first()
            
            if existing:
                raise serializers.ValidationError({
                    'detail': f'Vous avez déjà une inscription active à cet événement (statut: {existing.statut}).',
                    'existing_registration_id': existing.id,
                    'existing_status': existing.statut
                })
        
        # ✅ 2. Vérifier que l'événement existe et est publié
        if not event:
            raise serializers.ValidationError({'event': 'Événement requis.'})
        
        if not event.est_publie:
            raise serializers.ValidationError({
                'event': 'Cet événement n\'est pas encore publié.'
            })
        
        # ✅ 3. Vérifier que le ticket appartient bien à cet événement
        if ticket and ticket.event != event:
            raise serializers.ValidationError({
                'ticket': 'Ce ticket n\'appartient pas à l\'événement sélectionné.'
            })
        
        # ✅ 4. Vérifier disponibilité du ticket EN TEMPS RÉEL
        if ticket:
            if ticket.quantite_disponible <= 0:
                raise serializers.ValidationError({
                    'ticket': f'Ce type de ticket n\'est plus disponible.'
                })
        
        # ✅ 5. Vérifier capacité de l'événement
        if event.capacite_max:
            inscriptions_confirmees = Registration.objects.filter(
                event=event,
                statut='confirmed'
            ).count()
            
            if inscriptions_confirmees >= event.capacite_max:
                raise serializers.ValidationError({
                    'event': 'Cet événement a atteint sa capacité maximale.'
                })
        
        return data
    
    def create(self, validated_data):
        """
        ✅ Création de l'inscription avec logique selon le type de ticket
        
        TICKET PAYANT → Confirmation automatique (l'organisateur est juste notifié)
        TICKET GRATUIT → En attente de validation manuelle par l'organisateur
        """
        request = self.context.get('request')
        user = request.user if request else None
        
        # Ajouter l'utilisateur aux données validées
        validated_data['user'] = user
        
        event = validated_data.get('event')
        ticket = validated_data.get('ticket')
        
        # ✅ LOGIQUE SELON LE PRIX DU TICKET
        is_free_ticket = ticket and ticket.prix == 0
        
        if is_free_ticket:
            # ❗ GRATUIT → En attente de validation manuelle
            validated_data['statut'] = 'pending'
            logger.info(f"🎟️ Ticket GRATUIT: inscription en attente de validation - user={user.id}, event={event.id}")
        else:
            # ✅ PAYANT → Confirmation automatique
            validated_data['statut'] = 'confirmed'
            logger.info(f"💳 Ticket PAYANT: confirmation automatique - user={user.id}, event={event.id}, prix={ticket.prix if ticket else 'N/A'}")
        
        # ✅ Créer l'inscription
        registration = super().create(validated_data)
        
        # ✅✅✅ CORRECTION MAJEURE : DÉCRÉMENTER LA QUANTITÉ DISPONIBLE
        if ticket:
            ticket.quantite_disponible -= 1
            ticket.save()
            logger.info(f"📉 Quantité mise à jour pour {ticket.nom_type}: reste {ticket.quantite_disponible} place(s)")
        
        # ✅ NOTIFICATIONS SELON LE TYPE DE TICKET
        if is_free_ticket:
            # 🎟️ GRATUIT → Notification à l'organisateur pour validation
            try:
                send_notification(
                    user=event.organisateur,
                    titre="Nouvelle inscription à valider",
                    message=f"{user.get_full_name() or user.username} souhaite participer à '{event.titre}' (Ticket gratuit). Veuillez valider ou refuser cette inscription.",
                    notification_type='inscription_pending',
                    sender=user,
                    event=event,
                    related_id=registration.id,
                    send_email=True
                )
                logger.info(f"✅ Notification VALIDATION envoyée à l'organisateur {event.organisateur.username}")
            except Exception as e:
                logger.error(f"❌ Erreur notification organisateur: {e}")
            
            # Notifier le participant que sa demande est en attente
            try:
                send_notification(
                    user=user,
                    titre="Inscription en attente de validation",
                    message=f"Votre demande d'inscription à '{event.titre}' a été enregistrée. L'organisateur va l'examiner prochainement.",
                    notification_type='inscription_pending',
                    event=event,
                    related_id=registration.id,
                    send_email=True
                )
                logger.info(f"✅ Notification ATTENTE envoyée à {user.username}")
            except Exception as e:
                logger.error(f"❌ Erreur notification participant: {e}")
        
        else:
            # 💳 PAYANT → Notification informative à l'organisateur
            try:
                ticket_info = f"{ticket.nom_type} - {ticket.prix} FCFA" if ticket else "Ticket payant"
                send_notification(
                    user=event.organisateur,
                    titre="Nouvelle inscription confirmée",
                    message=f"✅ {user.get_full_name() or user.username} s'est inscrit à '{event.titre}' ({ticket_info}).",
                    notification_type='inscription_approved',
                    sender=user,
                    event=event,
                    related_id=registration.id,
                    send_email=True
                )
                logger.info(f"✅ Notification INFO envoyée à l'organisateur {event.organisateur.username}")
            except Exception as e:
                logger.error(f"❌ Erreur notification organisateur: {e}")
            
            # Notifier le participant de la confirmation
            try:
                send_notification(
                    user=user,
                    titre="Inscription confirmée ✅",
                    message=f"Félicitations ! Votre inscription à '{event.titre}' a été confirmée. Vous recevrez votre billet par email.",
                    notification_type='inscription_approved',
                    event=event,
                    related_id=registration.id,
                    send_email=True,
                    send_push=True
                )
                logger.info(f"✅ Notification CONFIRMATION envoyée à {user.username}")
            except Exception as e:
                logger.error(f"❌ Erreur notification participant: {e}")
        
        return registration


class RegistrationUpdateSerializer(serializers.ModelSerializer):
    """Serializer pour mise à jour du statut d'inscription (organisateur uniquement)"""
    
    class Meta:
        model = Registration
        fields = ['id', 'statut', 'a_participe']
        read_only_fields = ['id']
    
    def validate_statut(self, value):
        """Valider les transitions de statut autorisées"""
        if value not in ['pending', 'confirmed', 'cancelled', 'rejected']:
            raise serializers.ValidationError(
                "Statut invalide. Choix: pending, confirmed, cancelled, rejected"
            )
        return value
    
    def update(self, instance, validated_data):
        """
        ✅ Mise à jour avec notifications selon le nouveau statut
        """
        old_statut = instance.statut
        new_statut = validated_data.get('statut', old_statut)
        
        # Mettre à jour l'instance
        instance = super().update(instance, validated_data)
        
        # ✅ Envoyer notification si changement de statut
        if old_statut != new_statut:
            self._send_status_notification(instance, new_statut)
        
        return instance
    
    def _send_status_notification(self, registration, new_statut):
        """Envoie notification selon le nouveau statut"""
        try:
            if new_statut == 'confirmed':
                send_notification(
                    user=registration.user,
                    titre="Inscription validée ✅",
                    message=f"Félicitations ! Votre inscription à '{registration.event.titre}' a été validée.",
                    notification_type='inscription_approved',
                    event=registration.event,
                    related_id=registration.id,
                    send_email=True,
                    send_push=True
                )
                logger.info(f"✅ Notification validation envoyée à {registration.user.username}")
            
            elif new_statut == 'rejected':
                send_notification(
                    user=registration.user,
                    titre="Inscription refusée",
                    message=f"Votre inscription à '{registration.event.titre}' n'a pas été acceptée.",
                    notification_type='inscription_rejected',
                    event=registration.event,
                    related_id=registration.id,
                    send_email=True
                )
                logger.info(f"✅ Notification rejet envoyée à {registration.user.username}")
            
            elif new_statut == 'cancelled':
                send_notification(
                    user=registration.event.organisateur,
                    titre="Inscription annulée",
                    message=f"{registration.user.username} a annulé son inscription à '{registration.event.titre}'.",
                    notification_type='inscription_rejected',
                    sender=registration.user,
                    event=registration.event,
                    related_id=registration.id
                )
                logger.info(f"✅ Notification annulation envoyée à l'organisateur")
        
        except Exception as e:
            logger.error(f"❌ Erreur envoi notification statut: {e}")


class RegistrationListSerializer(RegistrationSerializer):
    """Serializer étendu pour liste d'inscriptions avec plus de détails"""
    
    event_date_debut = serializers.DateTimeField(source='event.date_debut', read_only=True)
    event_lieu = serializers.CharField(source='event.lieu', read_only=True)
    event_image = serializers.ImageField(source='event.image_couverture', read_only=True)
    
    class Meta(RegistrationSerializer.Meta):
        fields = RegistrationSerializer.Meta.fields + [
            'event_date_debut', 'event_lieu', 'event_image'
        ]


class RegistrationDetailSerializer(RegistrationListSerializer):
    """Serializer détaillé pour une inscription individuelle (utilisé par retrieve)"""
    
    # Informations complètes de l'utilisateur
    user_full_name = serializers.SerializerMethodField()
    
    # Informations complètes de l'événement
    event_description = serializers.CharField(source='event.description', read_only=True)
    event_organisateur = serializers.CharField(source='event.organisateur.username', read_only=True)
    
    # Informations complètes du ticket
    ticket_description = serializers.CharField(source='ticket.description', read_only=True)
    ticket_quantite_disponible = serializers.IntegerField(source='ticket.quantite_disponible', read_only=True)
    
    def get_user_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
    
    class Meta(RegistrationListSerializer.Meta):
        fields = RegistrationListSerializer.Meta.fields + [
            'user_full_name',
            'event_description', 'event_organisateur',
            'ticket_description', 'ticket_quantite_disponible'
        ]