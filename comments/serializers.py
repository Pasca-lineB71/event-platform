# comments/serializers.py
from rest_framework import serializers
from .models import Comment

class CommentSerializer(serializers.ModelSerializer):
    """Serializer pour les commentaires"""
    user_nom = serializers.CharField(source='user.get_full_name', read_only=True)
    user_photo = serializers.ImageField(source='user.photo_profil', read_only=True)
    
    class Meta:
        model = Comment
        fields = [
            'id', 'user', 'user_nom', 'user_photo', 'event',
            'contenu', 'date_creation', 'date_modification', 'nombre_likes'
        ]
        read_only_fields = ['id', 'user', 'date_creation', 'date_modification']
    
    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)