# payments/views.py
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Payment
from .serializers import PaymentSerializer
from registrations.models import Registration
import uuid
import logging

logger = logging.getLogger(__name__)

class PaymentViewSet(viewsets.ModelViewSet):
    """ViewSet pour gérer les paiements"""
    queryset = Payment.objects.select_related(
        'registration__ticket', 
        'registration__event',
        'ticket'
    ).all()
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filtrer selon l'utilisateur"""
        user = self.request.user
        return self.queryset.filter(registration__user=user)
    
    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    def simuler_paiement(self, request):
        """
        Simuler un paiement pour une inscription
        Body: {
            "registration_id": 1,
            "methode_paiement": "card" | "mobile" | "cash"
        }
        """
        try:
            registration_id = request.data.get('registration_id')
            methode_paiement = request.data.get('methode_paiement', 'card')
            
            logger.info(f"📥 Simulation paiement")
            logger.info(f"   └─ Registration ID: {registration_id}")
            logger.info(f"   └─ Méthode: {methode_paiement}")
            logger.info(f"   └─ Utilisateur: {request.user.username} (ID: {request.user.id})")
            
            # ✅ Validation
            if not registration_id:
                logger.error("❌ registration_id manquant")
                return Response(
                    {"error": "L'ID de l'inscription est requis."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # ✅ Récupérer l'inscription avec relations
            try:
                registration = Registration.objects.select_related(
                    'ticket', 
                    'event', 
                    'user'
                ).get(id=registration_id, user=request.user)
                
                logger.info(f"📋 Inscription trouvée:")
                logger.info(f"   └─ Event: {registration.event.titre}")
                logger.info(f"   └─ Ticket: {registration.ticket.nom_type}")
                logger.info(f"   └─ Prix: {registration.ticket.prix} FCFA")
                
            except Registration.DoesNotExist:
                logger.error(f"❌ Inscription {registration_id} introuvable pour user {request.user.id}")
                return Response(
                    {"error": "Inscription introuvable."},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # ✅ Vérifier si un paiement existe déjà
            if hasattr(registration, 'payment'):
                logger.warning(f"⚠️ Paiement déjà existant (ID: {registration.payment.id})")
                return Response(
                    {
                        "error": "Un paiement existe déjà pour cette inscription.",
                        "payment_id": registration.payment.id,
                        "transaction_id": registration.payment.transaction_id
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # ✅ Récupérer le ticket
            ticket = registration.ticket
            
            # ✅ Vérifier si le billet est gratuit
            if ticket.prix == 0 or getattr(ticket, 'est_gratuit', False):
                logger.info(f"🎫 Billet gratuit - Confirmation directe")
                registration.statut = 'confirmed'
                registration.save()
                return Response({
                    "success": True,
                    "message": "Inscription confirmée (billet gratuit).",
                    "registration": {
                        "id": registration.id,
                        "code_qr": registration.code_qr,
                        "statut": registration.statut
                    }
                }, status=status.HTTP_200_OK)
            
            # ✅ Générer un transaction_id unique
            transaction_id = f"TXN-{uuid.uuid4().hex[:12].upper()}"
            logger.info(f"💰 Création paiement:")
            logger.info(f"   └─ Montant: {ticket.prix} FCFA")
            logger.info(f"   └─ Transaction: {transaction_id}")
            
            # ✅ CRÉER LE PAIEMENT AVEC LE CHAMP TICKET
            payment = Payment.objects.create(
                registration=registration,
                ticket=ticket,  # ⚠️ IMPORTANT : Inclure le ticket
                montant=ticket.prix,
                methode_paiement=methode_paiement,
                statut='completed',  # Simulation : toujours réussi
                transaction_id=transaction_id
            )
            
            logger.info(f"✅ Paiement créé (ID: {payment.id})")
            
            # ✅ Confirmer l'inscription
            registration.statut = 'confirmed'
            registration.save()
            logger.info(f"✅ Inscription confirmée")
            
            # ✅ Retourner la réponse
            return Response({
                "success": True,
                "message": "Paiement effectué avec succès !",
                "payment": {
                    "id": payment.id,
                    "transaction_id": payment.transaction_id,
                    "montant": str(payment.montant),
                    "methode": payment.methode_paiement,
                    "statut": payment.statut
                },
                "registration": {
                    "id": registration.id,
                    "code_qr": registration.code_qr,
                    "statut": registration.statut
                }
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            logger.error(f"❌ ERREUR CRITIQUE:")
            logger.error(f"   └─ Message: {str(e)}")
            logger.error(f"   └─ Type: {type(e).__name__}")
            
            import traceback
            logger.error("📜 Stacktrace complète:")
            logger.error(traceback.format_exc())
            
            return Response(
                {
                    'error': f'Erreur serveur: {str(e)}',
                    'type': type(e).__name__
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def demander_remboursement(self, request, pk=None):
        """Demander le remboursement d'un paiement"""
        try:
            payment = self.get_object()
            
            logger.info(f"💵 Demande de remboursement pour paiement {payment.id}")
            
            # ✅ Vérifier la propriété
            if payment.registration.user != request.user:
                logger.error(f"❌ Utilisateur {request.user.id} n'est pas propriétaire")
                return Response(
                    {"error": "Ce paiement ne vous appartient pas."},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            # ✅ Vérifier le statut
            if payment.statut == 'refunded':
                logger.warning(f"⚠️ Paiement déjà remboursé")
                return Response(
                    {"error": "Ce paiement a déjà été remboursé."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if payment.statut != 'completed':
                logger.warning(f"⚠️ Paiement non complété (statut: {payment.statut})")
                return Response(
                    {"error": "Seuls les paiements complétés peuvent être remboursés."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # ✅ Simuler le remboursement
            payment.statut = 'refunded'
            payment.save()
            logger.info(f"✅ Paiement remboursé")
            
            # ✅ Annuler l'inscription
            registration = payment.registration
            registration.statut = 'cancelled'
            registration.save()
            logger.info(f"✅ Inscription annulée")
            
            # ✅ Libérer le billet
            ticket = registration.ticket
            if hasattr(ticket, 'quantite_vendue'):
                ticket.quantite_vendue = max(0, ticket.quantite_vendue - 1)
                ticket.save()
                logger.info(f"✅ Place libérée (quantité vendue: {ticket.quantite_vendue})")
            
            return Response({
                "success": True,
                "message": "Remboursement effectué avec succès.",
                "montant_rembourse": str(payment.montant)
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"❌ Erreur remboursement: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )