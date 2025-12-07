# messages/admin.py
from django.contrib import admin
from messagerie.models import Message

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['expediteur', 'destinataire', 'contenu_court', 'date_envoi', 'est_lu']
    list_filter = ['est_lu', 'date_envoi']
    search_fields = ['expediteur__username', 'destinataire__username', 'contenu']
    readonly_fields = ['date_envoi']
    date_hierarchy = 'date_envoi'
    
    def contenu_court(self, obj):
        return obj.contenu[:50] + '...' if len(obj.contenu) > 50 else obj.contenu
    contenu_court.short_description = 'Contenu'