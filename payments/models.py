# payments/models.py
from django.db import models
from registrations.models import Registration
from tickets.models import Ticket

class Payment(models.Model):
    """Paiements pour les billets"""
    PAYMENT_METHODS = [
        ('card', 'Carte bancaire'),
        ('mobile', 'Mobile Money'),
        ('cash', 'Espèces'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('completed', 'Complété'),
        ('failed', 'Échoué'),
        ('refunded', 'Remboursé'),
    ]
    
    registration = models.OneToOneField(
        Registration,
        on_delete=models.CASCADE,
        related_name='payment'
    )
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.PROTECT,
        related_name='payments'
    )
    montant = models.DecimalField(max_digits=10, decimal_places=2)
    methode_paiement = models.CharField(
        max_length=20,
        choices=PAYMENT_METHODS
    )
    date_paiement = models.DateTimeField(auto_now_add=True)
    statut = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    transaction_id = models.CharField(max_length=100, unique=True)
    
    class Meta:
        db_table = 'payments'
        verbose_name = 'Paiement'
        verbose_name_plural = 'Paiements'
        ordering = ['-date_paiement']
        indexes = [
            models.Index(fields=['transaction_id']),
            models.Index(fields=['statut']),
        ]
    
    def __str__(self):
        return f"Paiement {self.transaction_id} - {self.montant}€"
