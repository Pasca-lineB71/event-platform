# events/serializers.py
from rest_framework import serializers
from .models import Event, Category
from datetime import timedelta

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'nom', 'description', 'icone']


class EventSerializer(serializers.ModelSerializer):
    organisateur_nom = serializers.CharField(source='organisateur.get_full_name', read_only=True)
    category_nom = serializers.CharField(source='category.nom', read_only=True)
    places_disponibles = serializers.IntegerField(read_only=True)
    est_complet = serializers.BooleanField(read_only=True)
    participants_count = serializers.IntegerField(read_only=True)  # 🆕 AJOUTÉ

    # 🔥 Convertir automatiquement l'image en URL accessible
    image_couverture = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            'id', 'organisateur', 'organisateur_nom', 'category', 'category_nom',
            'titre', 'description', 'date_debut', 'date_fin', 'lieu', 'adresse',
            'latitude', 'longitude', 'capacite_max', 'image_couverture', 'statut',
            'est_publie', 'date_creation', 'places_disponibles', 'est_complet',
            'participants_count'  # 🆕 AJOUTÉ
        ]
        read_only_fields = ['id', 'date_creation', 'organisateur']
        extra_kwargs = {
            'date_fin': {'required': False, 'allow_null': True},
            'adresse': {'required': False},
            'category': {'required': False, 'allow_null': True},
            'image_couverture': {'required': False, 'allow_null': True},
            'statut': {'required': False},
            'est_publie': {'required': False},
        }

    def get_image_couverture(self, obj):
        if obj.image_couverture:
            return self.context["request"].build_absolute_uri(obj.image_couverture.url)
        return None

    def to_representation(self, instance):
        data = super().to_representation(instance)
        
        if instance.date_fin and instance.date_debut:
            debut_date = instance.date_debut.date()
            fin_date = instance.date_fin.date()
            diff_heures = (instance.date_fin - instance.date_debut).total_seconds() / 3600
            
            if debut_date == fin_date:
                data['date_fin'] = None
            elif (diff_heures == 24 and 
                  instance.date_debut.hour == instance.date_fin.hour and 
                  instance.date_debut.minute == instance.date_fin.minute):
                data['date_fin'] = None
        
        return data

    def create(self, validated_data):
        validated_data['organisateur'] = self.context['request'].user

        if 'adresse' not in validated_data:
            validated_data['adresse'] = validated_data.get('lieu', '')
        if 'category' not in validated_data:
            validated_data['category'] = None
        if 'capacite_max' not in validated_data:
            validated_data['capacite_max'] = validated_data.get('nombre_participants', 100)
        if 'statut' not in validated_data:
            validated_data['statut'] = 'draft'
        if 'est_publie' not in validated_data:
            validated_data['est_publie'] = False
        if 'image_couverture' not in validated_data:
            validated_data['image_couverture'] = None

        return super().create(validated_data)

    def update(self, instance, validated_data):
        if 'date_fin' in validated_data and validated_data['date_fin'] is None:
            instance.date_fin = None
        
        return super().update(instance, validated_data)


class EventListSerializer(serializers.ModelSerializer):
    organisateur_nom = serializers.CharField(source='organisateur.get_full_name', read_only=True)
    category_nom = serializers.CharField(source='category.nom', read_only=True)
    places_disponibles = serializers.IntegerField(read_only=True)
    participants_count = serializers.IntegerField(read_only=True)  # 🆕 AJOUTÉ

    image_couverture = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            'id', 'titre', 'date_debut', 'lieu', 'capacite_max',
            'image_couverture', 'category_nom', 'organisateur_nom',
            'places_disponibles', 'statut', 'participants_count'  # 🆕 AJOUTÉ
        ]

    def get_image_couverture(self, obj):
        if obj.image_couverture:
            return self.context["request"].build_absolute_uri(obj.image_couverture.url)
        return None
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        
        if instance.date_fin and instance.date_debut:
            debut_date = instance.date_debut.date()
            fin_date = instance.date_fin.date()
            diff_heures = (instance.date_fin - instance.date_debut).total_seconds() / 3600
            
            if (debut_date == fin_date or 
                (diff_heures == 24 and 
                 instance.date_debut.hour == instance.date_fin.hour and 
                 instance.date_debut.minute == instance.date_fin.minute)):
                data['date_fin'] = None
            else:
                data['date_fin'] = instance.date_fin.strftime('%Y-%m-%d %H:%M:%S')
        else:
            data['date_fin'] = None
        
        return data


class EventDetailSerializer(serializers.ModelSerializer):
    """Serializer détaillé pour un événement avec statistiques des billets"""
    organisateur_nom = serializers.CharField(source='organisateur.get_full_name', read_only=True)
    category = CategorySerializer(read_only=True)
    places_disponibles = serializers.IntegerField(read_only=True)
    est_complet = serializers.BooleanField(read_only=True)
    participants_count = serializers.IntegerField(read_only=True)  # 🆕 AJOUTÉ
    image_couverture = serializers.SerializerMethodField()
    
    # 🎯 Ajout des statistiques des billets
    ticket_statistics = serializers.SerializerMethodField()
    
    def get_ticket_statistics(self, obj):
        """Récupère les statistiques calculées depuis le modèle"""
        return obj.get_ticket_statistics()
    
    def get_image_couverture(self, obj):
        if obj.image_couverture:
            return self.context["request"].build_absolute_uri(obj.image_couverture.url)
        return None
    
    class Meta:
        model = Event
        fields = [
            'id', 'titre', 'description', 'date_debut', 'date_fin',
            'lieu', 'adresse', 'latitude', 'longitude',
            'capacite_max', 'places_disponibles', 'est_complet',
            'participants_count',  # 🆕 AJOUTÉ
            'image_couverture', 'statut', 'est_publie',
            'organisateur', 'organisateur_nom', 'category',
            'date_creation', 'date_modification',
            'ticket_statistics'
        ]
        read_only_fields = ['id', 'date_creation', 'date_modification', 'organisateur']
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        
        if instance.date_fin and instance.date_debut:
            debut_date = instance.date_debut.date()
            fin_date = instance.date_fin.date()
            diff_heures = (instance.date_fin - instance.date_debut).total_seconds() / 3600
            
            if debut_date == fin_date:
                data['date_fin'] = None
            elif (diff_heures == 24 and 
                  instance.date_debut.hour == instance.date_fin.hour and 
                  instance.date_debut.minute == instance.date_fin.minute):
                data['date_fin'] = None
        
        return data