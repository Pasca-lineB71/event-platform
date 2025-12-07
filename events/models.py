# events/models.py
from django.db import models
from django.core.validators import MinValueValidator
from users.models import User

class Category(models.Model):
    """Catégories d'événements"""
    nom = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    icone = models.CharField(max_length=50, blank=True)
    
    class Meta:
        db_table = 'categories'
        verbose_name = 'Catégorie'
        verbose_name_plural = 'Catégories'
        ordering = ['nom']
    
    def __str__(self):
        return self.nom

class Event(models.Model):
    """Événements"""
    STATUS_CHOICES = [
        ('draft', 'Brouillon'),
        ('published', 'Publié'),
        ('cancelled', 'Annulé'),
        ('completed', 'Terminé'),
    ]
    
    organisateur = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='events_organises'
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='events',
        null=True,
        blank=True,
    )
    titre = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    date_debut = models.DateTimeField()
    date_fin = models.DateTimeField(
        null=True,
        blank=True,
    )
    lieu = models.CharField(max_length=200)
    adresse = models.CharField(
        max_length=300,
        blank=True,
    )
    latitude = models.DecimalField(
        max_digits=9, 
        decimal_places=6, 
        null=True, 
        blank=True
    )
    longitude = models.DecimalField(
        max_digits=9, 
        decimal_places=6, 
        null=True, 
        blank=True
    )
    capacite_max = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )
    image_couverture = models.ImageField(
        upload_to='events/', 
        null=True, 
        blank=True
    )
    statut = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='draft'
    )
    est_publie = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'events'
        verbose_name = 'Événement'
        verbose_name_plural = 'Événements'
        ordering = ['-date_debut']
        indexes = [
            models.Index(fields=['date_debut', 'statut']),
            models.Index(fields=['organisateur', 'statut']),
            models.Index(fields=['category']),
        ]
    
    def __str__(self):
        return self.titre
    
    @property
    def places_disponibles(self):
        """Calcule le nombre de places disponibles basé sur les billets"""
        stats = self.get_ticket_statistics()
        return stats['total_disponibles']
    
    @property
    def est_complet(self):
        """Vérifie si l'événement est complet"""
        return self.places_disponibles <= 0
    
    @property
    def participants_count(self):
        """Nombre de participants (billets vendus)"""
        stats = self.get_ticket_statistics()
        return stats['total_vendus']
    
    def get_ticket_statistics(self):
        """Calcule les statistiques des billets de l'événement"""
        tickets = self.tickets.all()
        
        # 🔥 CORRECTION : total_crees = somme de TOUTES les quantités disponibles
        # (pas le nombre de types de billets)
        total_crees = sum(ticket.quantite_disponible for ticket in tickets)
        total_vendus = sum(ticket.quantite_vendue for ticket in tickets)
        total_disponibles = sum(ticket.restant for ticket in tickets)
        
        # Détails par type de billet
        details_par_type = []
        for ticket in tickets:
            pourcentage_vendus = 0
            if ticket.quantite_disponible > 0:
                pourcentage_vendus = round(
                    (ticket.quantite_vendue / ticket.quantite_disponible) * 100, 
                    2
                )
            
            details_par_type.append({
                'id': ticket.id,
                'nom_type': ticket.nom_type,
                'prix': float(ticket.prix),
                'vendus': ticket.quantite_vendue,
                'disponibles': ticket.restant,
                'total': ticket.quantite_disponible,
                'pourcentage_vendus': pourcentage_vendus,
                'est_epuise': ticket.quantite_vendue >= ticket.quantite_disponible,
                'est_gratuit': ticket.est_gratuit
            })
        
        return {
            'total_crees': total_crees,  # 🔥 Maintenant c'est la SOMME de tous les billets
            'total_vendus': total_vendus,
            'total_disponibles': total_disponibles,
            'details_par_type': details_par_type
        }