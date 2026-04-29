from django.conf import settings
from django.db import transaction
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from wallet.models import LedgerEntry
from wallet.views import get_balance
from .models import Tip, TipPurchase, TipBundle
from .serializers import TipSerializer, TipPurchaseSerializer, TipBundleSerializer


class TipListView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = TipSerializer

    def get_queryset(self):
        qs = Tip.objects.select_related(
            'match__competition__sport',
            'match__competition__league__country',
            'match__home_team',
            'match__away_team',
        ).prefetch_related('purchases')
        sport = self.request.query_params.get('sport')
        tip_type = self.request.query_params.get('type')
        if sport:
            qs = qs.filter(match__competition__sport__slug=sport)
        if tip_type in ('free', 'paid'):
            qs = qs.filter(tip_type=tip_type)
        return qs.filter(status='pending')

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['request'] = self.request
        return ctx


class PurchaseTipView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        try:
            tip = Tip.objects.get(pk=pk)
        except Tip.DoesNotExist:
            return Response({'detail': 'Tip not found.'}, status=status.HTTP_404_NOT_FOUND)

        if tip.tip_type == 'free':
            return Response(
                {'detail': 'This tip is free — no purchase needed.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if TipPurchase.objects.filter(user=request.user, tip=tip).exists():
            return Response(
                {'detail': 'You have already purchased this tip.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        bundle, _ = TipBundle.objects.get_or_create(user=request.user)
        use_free = bool(request.data.get('use_free_tip', False))

        if use_free:
            if bundle.free_tips_available <= 0:
                return Response(
                    {'detail': 'No free tips available. Buy more paid tips to earn one.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            amount_paid = 0
            bundle.free_tips_used += 1
            bundle.save()
        else:
            balance = get_balance(request.user)
            if balance['cash'] < tip.price:
                return Response(
                    {'detail': f'Insufficient balance. Need TZS {tip.price}, have TZS {balance["cash"]}.'},
                    status=status.HTTP_402_PAYMENT_REQUIRED,
                )
            idem_key = f'tip-{tip.id}-{request.user.id}'
            LedgerEntry.objects.create(
                user=request.user,
                account='cash',
                direction='debit',
                amount=tip.price,
                currency='TZS',
                entry_type='adjustment',
                reference=f'tip-purchase-{tip.id}',
                idempotency_key=idem_key,
            )
            amount_paid = tip.price
            bundle.paid_tips_count += 1
            per_free = getattr(settings, 'TIPS_PER_FREE_TIP', 3)
            if bundle.paid_tips_count % per_free == 0:
                bundle.free_tips_earned += 1
            bundle.save()

        purchase = TipPurchase.objects.create(
            user=request.user,
            tip=tip,
            amount_paid=amount_paid,
            is_free_unlock=use_free,
        )
        earned_free = not use_free and (bundle.paid_tips_count % getattr(settings, 'TIPS_PER_FREE_TIP', 3) == 0)
        return Response({
            'purchase': TipPurchaseSerializer(purchase, context={'request': request}).data,
            'bundle': TipBundleSerializer(bundle).data,
            'earned_free_tip': earned_free,
        }, status=status.HTTP_201_CREATED)


class MyTipsView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = TipPurchaseSerializer

    def get_queryset(self):
        return TipPurchase.objects.filter(user=self.request.user).select_related(
            'tip__match__competition__sport',
            'tip__match__home_team',
            'tip__match__away_team',
        )

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['request'] = self.request
        return ctx


class MyBundleView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        bundle, _ = TipBundle.objects.get_or_create(user=request.user)
        return Response(TipBundleSerializer(bundle).data)
