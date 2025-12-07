# photos/models.py
from django.db import models
from users.models import User
from events.models import Event

class Photo(models.Model):
    """Photos d'événements"""
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='photos'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='photos'
    )
    url = models.ImageField(upload_to='event_photos/')
    legende = models.CharField(max_length=300, blank=True)
    date_ajout = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'photos'
        verbose_name = 'Photo'
        verbose_name_plural = 'Photos'
        ordering = ['-date_ajout']
        indexes = [
            models.Index(fields=['event', '-date_ajout']),
        ]
    
    def __str__(self):
        return f"Photo de {self.event.titre} par {self.user.get_full_name()}"