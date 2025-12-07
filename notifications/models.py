# notifications/models.py
from django.db import models
from django.contrib.auth import get_user_model
from events.models import Event

User = get_user_model()

class Notification(models.Model):
    """
    ✅ Notifications SYSTÈME uniquement
    ❌ Les messages privés sont gérés dans un modèle séparé (DirectMessage)
    """

    TYPE_CHOICES = [
        ('inscription_pending', 'Inscription en attente'),
        ('inscription_approved', 'Inscription validée'),
        ('inscription_rejected', 'Inscription rejetée'),
        ('payment_confirmed', 'Paiement confirmé'),
        ('event_updated', 'Mise à jour événement'),
        ('event_cancelled', 'Événement annulé'),
        ('ticket_reminder', 'Rappel événement'),
        # ❌ RETIRÉS : 'message_new', 'comment_reply' → Gérés par DirectMessage
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    sender = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="sent_notifications")
    event = models.ForeignKey(Event, null=True, blank=True, on_delete=models.CASCADE)

    titre = models.CharField(max_length=200)
    message = models.TextField()

    type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    related_id = models.IntegerField(null=True, blank=True, help_text="ID de l'inscription, paiement, etc.")

    est_lue = models.BooleanField(default=False)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_creation']
        indexes = [
            models.Index(fields=['user', 'est_lue']),
            models.Index(fields=['type', 'date_creation']),
        ]

    def __str__(self):
        return f"{self.type} → {self.user.username}"