# registrations/models.py
from django.db import models
from users.models import User
from events.models import Event
from tickets.models import Ticket
import uuid

class Registration(models.Model):
    """Inscriptions aux événements"""
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('confirmed', 'Confirmé'),
        ('cancelled', 'Annulé'),
    ]
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='registrations'
    )
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='registrations'
    )
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.PROTECT,
        related_name='registrations'
    )
    date_inscription = models.DateTimeField(auto_now_add=True)
    statut = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    code_qr = models.CharField(max_length=100, unique=True, blank=True)
    a_participe = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'registrations'
        verbose_name = 'Inscription'
        verbose_name_plural = 'Inscriptions'
        unique_together = ['user', 'event']
        ordering = ['-date_inscription']
        indexes = [
            models.Index(fields=['user', 'statut']),
            models.Index(fields=['event', 'statut']),
            models.Index(fields=['code_qr']),
        ]
    
    def save(self, *args, **kwargs):
        """Génère automatiquement un code QR unique"""
        if not self.code_qr:
            self.code_qr = str(uuid.uuid4())
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.event.titre}"

