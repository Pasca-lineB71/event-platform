
# payments/admin.py
from django.contrib import admin
from .models import Payment

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['transaction_id', 'registration', 'montant', 'methode_paiement', 'statut', 'date_paiement']
    list_filter = ['statut', 'methode_paiement', 'date_paiement']
    search_fields = ['transaction_id', 'registration__user__username']
    readonly_fields = ['date_paiement']
    date_hierarchy = 'date_paiement'