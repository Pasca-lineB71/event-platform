# comments/models.py
from django.db import models
from users.models import User
from events.models import Event

class Comment(models.Model):
    """Commentaires sur les événements"""
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='comments'
    )
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='comments'
    )
    contenu = models.TextField()
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    nombre_likes = models.PositiveIntegerField(default=0)
    
    class Meta:
        db_table = 'comments'
        verbose_name = 'Commentaire'
        verbose_name_plural = 'Commentaires'
        ordering = ['-date_creation']
        indexes = [
            models.Index(fields=['event', '-date_creation']),
        ]
    
    def __str__(self):
        return f"Commentaire de {self.user.get_full_name()} sur {self.event.titre}"

