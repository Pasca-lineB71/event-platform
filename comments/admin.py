# comments/admin.py
from django.contrib import admin
from .models import Comment

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['user', 'event', 'contenu_court', 'date_creation', 'nombre_likes']
    list_filter = ['date_creation']
    search_fields = ['user__username', 'event__titre', 'contenu']
    readonly_fields = ['date_creation', 'date_modification']
    date_hierarchy = 'date_creation'
    
    def contenu_court(self, obj):
        return obj.contenu[:50] + '...' if len(obj.contenu) > 50 else obj.contenu
    contenu_court.short_description = 'Contenu'