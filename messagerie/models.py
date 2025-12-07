# messagerie/models.py (Messagerie privée)
from django.db import models
from users.models import User

class Message(models.Model):
    """Messages privés entre utilisateurs"""
    expediteur = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='messages_envoyes'
    )
    destinataire = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='messages_recus'
    )
    contenu = models.TextField()
    date_envoi = models.DateTimeField(auto_now_add=True)
    est_lu = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'messages'
        verbose_name = 'Message'
        verbose_name_plural = 'Messages'
        ordering = ['-date_envoi']
        indexes = [
            models.Index(fields=['destinataire', 'est_lu']),
            models.Index(fields=['expediteur', '-date_envoi']),
        ]
    
    def __str__(self):
        return f"De {self.expediteur.get_full_name()} à {self.destinataire.get_full_name()}"

