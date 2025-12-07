# tickets/models.py
from django.db import models
from django.core.validators import MinValueValidator
from events.models import Event

class Ticket(models.Model):
    """Types de billets pour les événements"""
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='tickets'
    )
    nom_type = models.CharField(max_length=100)
    prix = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    quantite_disponible = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )
    quantite_vendue = models.PositiveIntegerField(default=0)
    description = models.TextField(blank=True)
    date_limite_vente = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'tickets'
        verbose_name = 'Billet'
        verbose_name_plural = 'Billets'
        unique_together = ['event', 'nom_type']
        indexes = [
            models.Index(fields=['event', 'prix']),
        ]
    
    def __str__(self):
        return f"{self.event.titre} - {self.nom_type} ({self.prix}€)"
    
    @property
    def disponible(self):
        """Vérifie si des billets sont disponibles"""
        return self.quantite_vendue < self.quantite_disponible
    
    @property
    def est_gratuit(self):
        """Vérifie si le billet est gratuit"""
        return self.prix == 0
    @property
    def restant(self):
        """Nombre de billets non vendus"""
        return self.quantite_disponible - self.quantite_vendue

