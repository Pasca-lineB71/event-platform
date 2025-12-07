# notifications/admin.py
from django.contrib import admin
from .models import Notification

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'titre', 'type', 'date_creation', 'est_lue']
    list_filter = ['type', 'est_lue', 'date_creation']
    search_fields = ['user__username', 'titre', 'message']
    readonly_fields = ['date_creation']
    date_hierarchy = 'date_creation'