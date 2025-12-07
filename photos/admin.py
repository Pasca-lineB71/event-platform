
# photos/admin.py
from django.contrib import admin
from .models import Photo

@admin.register(Photo)
class PhotoAdmin(admin.ModelAdmin):
    list_display = ['event', 'user', 'legende', 'date_ajout']
    list_filter = ['date_ajout']
    search_fields = ['event__titre', 'user__username', 'legende']
    readonly_fields = ['date_ajout']
    date_hierarchy = 'date_ajout'