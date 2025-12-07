# photos/serializers.py
from rest_framework import serializers
from .models import Photo

class PhotoSerializer(serializers.ModelSerializer):
    """Serializer pour les photos"""
    user_nom = serializers.CharField(source='user.get_full_name', read_only=True)
    event_titre = serializers.CharField(source='event.titre', read_only=True)
    
    class Meta:
        model = Photo
        fields = [
            'id', 'event', 'event_titre', 'user', 'user_nom',
            'url', 'legende', 'date_ajout'
        ]
        read_only_fields = ['id', 'user', 'date_ajout']
    
    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)