# registrations/views.py
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Registration
from .serializers import RegistrationSerializer, RegistrationListSerializer
from notifications.models import Notification
import uuid
import sys

class RegistrationViewSet(viewsets.ModelViewSet):
    """ViewSet pour gérer les inscriptions"""
    queryset = Registration.objects.select_related('user', 'event', 'ticket').all()
    serializer_class = RegistrationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return RegistrationListSerializer
        return RegistrationSerializer
    
    def get_queryset(self):
        user = self.request.user
        event_id = self.request.query_params.get('event')
        if self.action in ['confirmer', 'refuser', 'verifier_qr']:
           return self.queryset.all()
        if event_id:
           return self.queryset.filter(event_id=event_id)
        
        return self.queryset.filter(user=user)

    def create(self, request, *args, **kwargs):
        """Override create pour auto-envoyer notif à l'organisateur"""
        
        print("\n" + "="*70, file=sys.stderr)
        print("🚀 DÉBUT CREATE REGISTRATION", file=sys.stderr)
        print("="*70, file=sys.stderr)
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        registration = serializer.save()
        
        print(f"\n✅ INSCRIPTION SAUVEGARDÉE", file=sys.stderr)
        print(f"   ID: {registration.id}", file=sys.stderr)
        print(f"   User: {request.user.username} (ID: {request.user.id})", file=sys.stderr)
        print(f"   Event: {registration.event.titre} (ID: {registration.event.id})", file=sys.stderr)
        print(f"   Ticket: {registration.ticket.nom_type}", file=sys.stderr)
        print(f"   Statut: {registration.statut}", file=sys.stderr)
        
        # Récupérer l'organisateur
        organizer = registration.event.organisateur
        print(f"\n🔍 VÉRIFICATION ORGANISATEUR", file=sys.stderr)
        print(f"   Organisateur: {organizer.username if organizer else 'None'} (ID: {organizer.id if organizer else 'N/A'})", file=sys.stderr)
        
        # Auto-créer notif pour organisateur
        if organizer and organizer != request.user:
            print(f"\n🔔 CRÉATION NOTIFICATION", file=sys.stderr)
            try:
                notif = Notification.objects.create(
                    user=organizer,
                    titre='Nouvelle inscription en attente',
                    message=f"{request.user.username} s'est inscrit à '{registration.event.titre}' avec '{registration.ticket.nom_type}' (Prix: {registration.ticket.prix} FCFA).",
                    type='inscription_pending',
                    event=registration.event,
                    sender=request.user,
                    related_id=registration.id,
                    est_lue=False
                )
                print(f"   ✅ NOTIFICATION CRÉÉE!", file=sys.stderr)
                
            except Exception as e:
                print(f"   ❌ ERREUR CRÉATION NOTIFICATION:", file=sys.stderr)
                print(f"   Message: {str(e)}", file=sys.stderr)
        
        print("="*70 + "\n", file=sys.stderr)
        
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def mes_inscriptions(self, request):
        """Obtenir les inscriptions de l'utilisateur connecté"""
        inscriptions = self.get_queryset().filter(user=request.user)
        serializer = self.get_serializer(inscriptions, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def annuler(self, request, pk=None):
        """Annuler une inscription"""
        registration = self.get_object()
        if registration.user != request.user:
            return Response(
                {"error": "Vous ne pouvez annuler que vos propres inscriptions."},
                status=403
            )
        if registration.statut == 'cancelled':
            return Response(
                {"error": "Cette inscription est déjà annulée."},
                status=400
            )
        
        registration.statut = 'cancelled'
        registration.save()
        
        # ✅ CORRECTION : RESTAURER la quantité disponible
        ticket = registration.ticket
        ticket.quantite_disponible += 1  # ← Incrémenter au lieu de décrémenter quantite_vendue
        ticket.save()
        print(f"📈 Quantité restaurée pour {ticket.nom_type}: {ticket.quantite_disponible} place(s)", file=sys.stderr)
        
        serializer = self.get_serializer(registration)
        return Response(serializer.data)
    
    @action(
        detail=True,
        methods=['post'],
        permission_classes=[IsAuthenticated],
        url_path='confirmer',
        url_name='confirmer'
    )
    def confirmer(self, request, pk=None):
        """Confirmer une inscription (pour organisateur)"""
        registration = self.get_object()

        
        # Vérifier que c'est bien l'organisateur
        if registration.event.organisateur_id != request.user.id:
           return Response(
                {"error": "Seul l'organisateur peut confirmer les inscriptions."},
                status=403
            )
        
        # Sauvegarder l'ancien statut pour vérifier s'il y a changement
        ancien_statut = registration.statut
        
        # Mettre à jour le statut
        registration.statut = 'confirmed'
        registration.save()
        
        # 🔔 NOTIFICATION AU PARTICIPANT
        print(f"\n🔔 ENVOI NOTIFICATION VALIDATION", file=sys.stderr)
        print(f"   Participant: {registration.user.username}", file=sys.stderr)
        print(f"   Event: {registration.event.titre}", file=sys.stderr)
        
        try:
            # Créer notification pour le participant
            Notification.objects.create(
                user=registration.user,  # Le participant
                titre='Inscription confirmée ✅',
                message=f"Votre inscription à '{registration.event.titre}' a été confirmée par l'organisateur. Vous pouvez maintenant accéder à votre QR code.",
                type='inscription_confirmed',
                event=registration.event,
                sender=request.user,  # L'organisateur
                related_id=registration.id,
                est_lue=False
            )
            print(f"   ✅ Notification envoyée au participant", file=sys.stderr)
            
        except Exception as e:
            print(f"   ❌ Erreur notification: {str(e)}", file=sys.stderr)
        
        serializer = self.get_serializer(registration)
        return Response(serializer.data)
    
    @action(
        detail=True,
        methods=['post'],
        permission_classes=[IsAuthenticated],
        url_path='refuser',
        url_name='refuser'
    )
    def refuser(self, request, pk=None):
        """Refuser une inscription (pour organisateur)"""
        registration = self.get_object()

    
        
        # Vérifier que c'est bien l'organisateur
        if registration.event.organisateur_id != request.user.id:
            return Response(
                {"error": "Seul l'organisateur peut refuser les inscriptions."},
                status=403
            )
        
        # Récupérer la raison optionnelle
        raison = request.data.get('raison', '')
        
        # Mettre à jour le statut
        registration.statut = 'cancelled'
        registration.save()
        
        # ✅ CORRECTION : RESTAURER la quantité disponible
        ticket = registration.ticket
        ticket.quantite_disponible += 1  # ← Incrémenter
        ticket.save()
        print(f"📈 Quantité restaurée pour {ticket.nom_type}: {ticket.quantite_disponible} place(s)", file=sys.stderr)
        
        # 🔔 NOTIFICATION AU PARTICIPANT
        print(f"\n🔔 ENVOI NOTIFICATION REFUS", file=sys.stderr)
        print(f"   Participant: {registration.user.username}", file=sys.stderr)
        print(f"   Event: {registration.event.titre}", file=sys.stderr)
        
        try:
            # Construire le message
            message = f"Votre inscription à '{registration.event.titre}' a été refusée par l'organisateur."
            if raison:
                message += f" Raison : {raison}"
            
            # Créer notification pour le participant
            Notification.objects.create(
                user=registration.user,  # Le participant
                titre='Inscription refusée ❌',
                message=message,
                type='inscription_refused',
                event=registration.event,
                sender=request.user,  # L'organisateur
                related_id=registration.id,
                est_lue=False
            )
            print(f"   ✅ Notification envoyée au participant", file=sys.stderr)
            
        except Exception as e:
            print(f"   ❌ Erreur notification: {str(e)}", file=sys.stderr)
        
        serializer = self.get_serializer(registration)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    def verifier_qr(self, request):
        """Vérifier un QR code et marquer la présence"""
        code_qr = request.data.get('code_qr')
        
        if not code_qr:
            return Response(
                {"error": "Le code QR est requis."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            registration = Registration.objects.get(code_qr=code_qr)
        except Registration.DoesNotExist:
            return Response(
                {"error": "Code QR invalide."},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if registration.event.organisateur_id != request.user.id:
            return Response(
                {"error": "Vous n'êtes pas l'organisateur de cet événement."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if registration.statut != 'confirmed':
            return Response(
                {
                    "error": "Cette inscription n'est pas confirmée.",
                    "statut": registration.statut
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if registration.a_participe:
            return Response(
                {
                    "message": "Participant déjà enregistré.",
                    "participant": {
                        "nom": registration.user.get_full_name(),
                        "ticket": registration.ticket.nom_type,
                        "deja_scanne": True
                    }
                }
            )
        
        registration.a_participe = True
        registration.save()
        
        return Response(
            {
                "success": True,
                "message": "Présence confirmée !",
                "participant": {
                    "nom": registration.user.get_full_name(),
                    "email": registration.user.email,
                    "ticket": registration.ticket.nom_type,
                    "prix": str(registration.ticket.prix)
                }
            }
        )
    
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def mon_qr_code(self, request, pk=None):
        """Obtenir le QR code d'une inscription"""
        registration = self.get_object()
        
        if registration.user != request.user:
            return Response(
                {"error": "Cette inscription ne vous appartient pas."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return Response({
            "code_qr": registration.code_qr,
            "event": registration.event.titre,
            "date": registration.event.date_debut,
            "lieu": registration.event.lieu,
            "ticket": registration.ticket.nom_type,
            "statut": registration.statut
        })