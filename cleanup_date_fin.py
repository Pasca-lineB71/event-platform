# cleanup_date_fin.py (place-le dans le dossier backend, même niveau que manage.py)
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')  # Remplace 'config.settings' par ton module settings si différent
django.setup()  # Bootstrap Django pour imports models

from events.models import Event
from datetime import timedelta

drafts = Event.objects.filter(statut='draft')
nettoyes = 0
for event in drafts:
    if event.date_fin and event.date_fin.date() == (event.date_debut.date() + timedelta(days=1)):
        event.date_fin = None
        event.save()
        print(f"Nettoyé {event.titre} (était +1 jour artificiel)")
        nettoyes += 1

print(f"Fini - {nettoyes} nettoyés. Vérifie nulls : ", Event.objects.filter(date_fin__isnull=True).count())