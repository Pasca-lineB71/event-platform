from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    """Modèle utilisateur personnalisé"""
    telephone = models.CharField(max_length=20, blank=True)
    photo_profil = models.ImageField(upload_to='profiles/', null=True, blank=True)
    date_inscription = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'users'
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'
        
        indexes = [
            models.Index(fields=['email']),
            
        ]
    
    def __str__(self):
        return f"{self.get_full_name()} ({self.email})"