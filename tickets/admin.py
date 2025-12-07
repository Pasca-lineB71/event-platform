
# tickets/admin.py
from django.contrib import admin
from .models import Ticket

@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ['nom_type', 'event', 'prix', 'quantite_disponible', 'quantite_vendue', 'disponible']
    list_filter = ['event', 'prix']
    search_fields = ['nom_type', 'event__titre']
    readonly_fields = ['quantite_vendue']


