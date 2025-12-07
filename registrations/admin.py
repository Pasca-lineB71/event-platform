from django.contrib import admin
from .models import Registration

@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ['user', 'event', 'ticket', 'statut', 'date_inscription', 'a_participe']
    list_filter = ['statut', 'a_participe', 'date_inscription']
    search_fields = ['user__username', 'user__email', 'event__titre', 'code_qr']
    readonly_fields = ['code_qr', 'date_inscription']
    date_hierarchy = 'date_inscription'