# notifications/utils.py
from .models import Notification
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.conf import settings
import logging

User = get_user_model()
logger = logging.getLogger(__name__)


def envoyer_notification(
    user,
    titre,
    message,
    notification_type='event_updated',
    sender=None,
    event=None,
    related_id=None,
    send_email=False,
    send_push=False
):
    """
    ✅ Crée une notification SYSTÈME en base de données
    ❌ Ne PAS utiliser pour les messages privés (utiliser DirectMessage)
    
    Args:
        user: Utilisateur recevant la notification (User object ou ID)
        titre: Titre de la notification
        message: Message de la notification
        notification_type: Type de notification (doit être dans TYPE_CHOICES)
        sender: (Optionnel) Utilisateur déclencheur
        event: (Optionnel) Événement lié
        related_id: (Optionnel) ID d'entité liée (inscription, paiement, etc.)
        send_email: (Bool) Envoyer aussi par email
        send_push: (Bool) Envoyer notification push (Firebase)
    
    Returns:
        Notification object créée
    """
    
    # ✅ Validation du type
    valid_types = dict(Notification.TYPE_CHOICES).keys()
    
    if notification_type not in valid_types:
        logger.error(f"Type de notification invalide: {notification_type}")
        raise ValueError(
            f"Type '{notification_type}' invalide. "
            f"Types valides : {', '.join(valid_types)}"
        )
    
    # ✅ Bloquer les types de messages privés
    if notification_type in ['message_new', 'comment_reply']:
        logger.error(f"Tentative d'envoi de message privé via notifications: {notification_type}")
        raise ValueError(
            "Les messages privés ne doivent pas utiliser envoyer_notification(). "
            "Utilisez le système de messagerie DirectMessage."
        )
    
    # ✅ Gérer user en tant qu'ID ou objet
    if isinstance(user, int):
        try:
            user = User.objects.get(id=user)
        except User.DoesNotExist:
            logger.error(f"Utilisateur {user} introuvable")
            raise ValueError(f"Utilisateur avec ID {user} introuvable")
    
    # ✅ Créer la notification en base de données
    try:
        notification = Notification.objects.create(
            user=user,
            titre=titre,
            message=message,
            type=notification_type,
            sender=sender,
            event=event,
            related_id=related_id
        )
        
        logger.info(f"✅ Notification créée: {notification.id} -> {user.username} ({notification_type})")
        
        # ✅ Envoyer email si demandé
        if send_email and user.email:
            try:
                send_notification_email(user, titre, message)
            except Exception as e:
                logger.error(f"Erreur envoi email notification: {e}")
        
        # ✅ Envoyer push si demandé
        if send_push:
            try:
                send_push_notification(user, titre, message)
            except Exception as e:
                logger.error(f"Erreur envoi push notification: {e}")
        
        return notification
        
    except Exception as e:
        logger.error(f"Erreur création notification: {e}")
        raise


def send_notification_email(user, titre, message):
    """
    Envoie une notification par email
    """
    if not user.email:
        logger.warning(f"Pas d'email pour {user.username}")
        return
    
    try:
        send_mail(
            subject=f"🔔 {titre}",
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
        logger.info(f"📧 Email envoyé à {user.email}")
    except Exception as e:
        logger.error(f"Erreur envoi email: {e}")
        raise


def send_push_notification(user, titre, message):
    """
    Envoie une notification push via Firebase (à implémenter)
    TODO: Intégrer Firebase Cloud Messaging
    """
    # ✅ Placeholder pour Firebase push
    logger.info(f"🔔 Push notification pour {user.username}: {titre}")
    
    # TODO: Implémenter Firebase FCM
    # from firebase_admin import messaging
    # try:
    #     message = messaging.Message(
    #         notification=messaging.Notification(
    #             title=titre,
    #             body=message,
    #         ),
    #         token=user.fcm_token,  # À ajouter dans le modèle User
    #     )
    #     response = messaging.send(message)
    #     logger.info(f"Push envoyé: {response}")
    # except Exception as e:
    #     logger.error(f"Erreur push: {e}")


# ========================================
# FONCTIONS SPÉCIFIQUES PAR TYPE D'ÉVÉNEMENT
# ========================================

def notifier_inscription_pending(organisateur, participant, event, inscription_id):
    """
    Notifie l'organisateur qu'une nouvelle inscription est en attente
    """
    return envoyer_notification(
        user=organisateur,
        titre="Nouvelle inscription",
        message=f"{participant.get_full_name() or participant.username} souhaite participer à {event.titre}",
        notification_type='inscription_pending',
        sender=participant,
        event=event,
        related_id=inscription_id,
        send_email=True  # Email à l'organisateur
    )


def notifier_inscription_approved(participant, event):
    """
    Notifie le participant que son inscription est validée
    """
    return envoyer_notification(
        user=participant,
        titre="Inscription validée ✅",
        message=f"Félicitations ! Votre inscription à l'événement '{event.titre}' a été validée.",
        notification_type='inscription_approved',
        event=event,
        send_email=True,
        send_push=True
    )


def notifier_inscription_rejected(participant, event, raison=None):
    """
    Notifie le participant que son inscription est rejetée
    """
    message_base = f"Votre inscription à l'événement '{event.titre}' n'a pas été acceptée."
    if raison:
        message_base += f"\n\nRaison : {raison}"
    
    return envoyer_notification(
        user=participant,
        titre="Inscription refusée",
        message=message_base,
        notification_type='inscription_rejected',
        event=event,
        send_email=True
    )


def notifier_paiement_confirme(participant, event, montant):
    """
    Notifie le participant que son paiement est confirmé
    """
    return envoyer_notification(
        user=participant,
        titre="Paiement confirmé ✅",
        message=f"Votre paiement de {montant} FCFA pour '{event.titre}' a été confirmé.",
        notification_type='payment_confirmed',
        event=event,
        send_email=True,
        send_push=True
    )


def notifier_event_updated(participants, event):
    """
    Notifie tous les participants qu'un événement a été modifié
    """
    notifications = []
    for participant in participants:
        notif = envoyer_notification(
            user=participant,
            titre="Événement mis à jour",
            message=f"L'événement '{event.titre}' a été modifié. Consultez les nouveaux détails.",
            notification_type='event_updated',
            event=event,
            send_push=True
        )
        notifications.append(notif)
    
    logger.info(f"✅ {len(notifications)} participants notifiés pour mise à jour événement {event.id}")
    return notifications


def notifier_event_cancelled(participants, event, raison=None):
    """
    Notifie tous les participants qu'un événement est annulé
    """
    message_base = f"L'événement '{event.titre}' a été annulé."
    if raison:
        message_base += f"\n\nRaison : {raison}"
    
    notifications = []
    for participant in participants:
        notif = envoyer_notification(
            user=participant,
            titre="⚠️ Événement annulé",
            message=message_base,
            notification_type='event_cancelled',
            event=event,
            send_email=True,
            send_push=True
        )
        notifications.append(notif)
    
    logger.info(f"✅ {len(notifications)} participants notifiés pour annulation événement {event.id}")
    return notifications


def notifier_rappel_evenement(participants, event, jours_avant=1):
    """
    Envoie un rappel aux participants X jours avant l'événement
    """
    message = f"Rappel : L'événement '{event.titre}' aura lieu dans {jours_avant} jour(s) !"
    if event.date_debut:
        message += f"\nDate : {event.date_debut.strftime('%d/%m/%Y à %H:%M')}"
    if event.lieu:
        message += f"\nLieu : {event.lieu}"
    
    notifications = []
    for participant in participants:
        notif = envoyer_notification(
            user=participant,
            titre=f"Rappel : {event.titre}",
            message=message,
            notification_type='ticket_reminder',
            event=event,
            send_push=True
        )
        notifications.append(notif)
    
    logger.info(f"✅ {len(notifications)} rappels envoyés pour événement {event.id}")
    return notifications


# ========================================
# ALIAS POUR COMPATIBILITÉ
# ========================================

# Alias anglais pour la fonction principale
send_notification = envoyer_notification