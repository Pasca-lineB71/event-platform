# messages/views.py
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from messagerie.models import Message
from messagerie.serializers import MessageSerializer
from django.db.models import Q

class MessageViewSet(viewsets.ModelViewSet):
    """ViewSet pour gérer les messages"""
    queryset = Message.objects.select_related('expediteur', 'destinataire').all()
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Voir seulement ses messages (envoyés et reçus)"""
        user = self.request.user
        queryset = self.queryset.filter(
            Q(expediteur=user) | Q(destinataire=user)
        )
        
        # ✅ Filtrage par conversation avec un utilisateur spécifique
        other_user_id = self.request.query_params.get('user', None)
        if other_user_id:
            try:
                other_user_id = int(other_user_id)
                queryset = queryset.filter(
                    Q(expediteur=user, destinataire_id=other_user_id) |
                    Q(expediteur_id=other_user_id, destinataire=user)
                )
            except (ValueError, TypeError):
                return queryset.none()
        
        return queryset.order_by('date_envoi')
    
    # ✅ NOUVEAU : Supprimer un message individuel
    def destroy(self, request, pk=None):
        """Supprimer un message (seulement si on l'a envoyé)"""
        message = self.get_object()
        
        # Seulement l'expéditeur peut supprimer
        if message.expediteur != request.user:
            return Response(
                {"error": "Vous ne pouvez supprimer que vos propres messages."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        message.delete()
        return Response(
            {"success": "Message supprimé"},
            status=status.HTTP_204_NO_CONTENT
        )
    
    # ✅ NOUVEAU : Supprimer une conversation entière
    @action(detail=False, methods=['delete'], url_path='conversation/(?P<user_id>[^/.]+)')
    def delete_conversation(self, request, user_id=None):
        """Supprimer tous les messages d'une conversation"""
        try:
            user_id = int(user_id)
        except (ValueError, TypeError):
            return Response(
                {"error": "ID utilisateur invalide"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Supprime tous les messages de la conversation
        deleted_count, _ = Message.objects.filter(
            Q(expediteur=request.user, destinataire_id=user_id) |
            Q(expediteur_id=user_id, destinataire=request.user)
        ).delete()
        
        return Response(
            {"success": f"{deleted_count} message(s) supprimé(s)"},
            status=status.HTTP_200_OK
        )
    
    @action(detail=False, methods=['get'])
    def recus(self, request):
        """Obtenir les messages reçus"""
        messages = Message.objects.filter(
            destinataire=request.user
        ).order_by('-date_envoi')
        serializer = self.get_serializer(messages, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def envoyes(self, request):
        """Obtenir les messages envoyés"""
        messages = Message.objects.filter(
            expediteur=request.user
        ).order_by('-date_envoi')
        serializer = self.get_serializer(messages, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def marquer_lu(self, request, pk=None):
        """Marquer un message comme lu"""
        message = self.get_object()
        if message.destinataire != request.user:
            return Response({"error": "Vous n'êtes pas le destinataire."}, status=403)
        message.est_lu = True
        message.save()
        serializer = self.get_serializer(message)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """Nombre de messages non lus"""
        count = Message.objects.filter(
            destinataire=request.user, 
            est_lu=False
        ).count()
        return Response({"count": count})
    
    @action(detail=False, methods=['get'])
    def conversations(self, request):
        """
        Liste des conversations (personnes avec qui on a échangé des messages)
        Retourne les derniers messages de chaque conversation
        """
        from django.db.models import Max, OuterRef, Subquery
        
        user = request.user
        
        # Récupère tous les utilisateurs avec qui on a échangé
        user_ids = Message.objects.filter(
            Q(expediteur=user) | Q(destinataire=user)
        ).values_list('expediteur_id', 'destinataire_id')
        
        # Extrait les IDs uniques (sauf le user actuel)
        all_user_ids = set()
        for exp_id, dest_id in user_ids:
            if exp_id != user.id:
                all_user_ids.add(exp_id)
            if dest_id != user.id:
                all_user_ids.add(dest_id)
        
        conversations = []
        for other_user_id in all_user_ids:
            # Dernier message de la conversation
            last_message = Message.objects.filter(
                Q(expediteur=user, destinataire_id=other_user_id) |
                Q(expediteur_id=other_user_id, destinataire=user)
            ).order_by('-date_envoi').first()
            
            if last_message:
                # Compte les messages non lus de cet utilisateur
                unread_count = Message.objects.filter(
                    expediteur_id=other_user_id,
                    destinataire=user,
                    est_lu=False
                ).count()
                
                conversations.append({
                    'user_id': other_user_id,
                    'username': last_message.expediteur.username if last_message.expediteur.id == other_user_id else last_message.destinataire.username,
                    'last_message': MessageSerializer(last_message).data,
                    'unread_count': unread_count
                })
        
        # Trie par date du dernier message (plus récent en premier)
        conversations.sort(key=lambda x: x['last_message']['date_envoi'], reverse=True)
        
        return Response(conversations)