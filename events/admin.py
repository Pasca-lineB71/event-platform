# events/admin.py
from django.contrib import admin
from .models import Event, Category

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['nom', 'description']
    search_fields = ['nom']


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['titre', 'organisateur', 'category', 'date_debut', 'lieu', 'statut', 'est_publie']
    list_filter = ['statut', 'est_publie', 'category', 'date_debut']
    search_fields = ['titre', 'description', 'lieu']
    date_hierarchy = 'date_debut'
    readonly_fields = ['date_creation', 'date_modification']
    
    fieldsets = (
        ('Informations principales', {
            'fields': ('titre', 'description', 'category', 'organisateur')
        }),
        ('Dates et lieu', {
            'fields': ('date_debut', 'date_fin', 'lieu', 'adresse', 'latitude', 'longitude')
        }),
        ('Capacité et statut', {
            'fields': ('capacite_max', 'statut', 'est_publie', 'image_couverture')
        }),
        ('Métadonnées', {
            'fields': ('date_creation', 'date_modification'),
            'classes': ('collapse',)
        }),
    )

