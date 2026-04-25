import uuid
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum, Q
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import LedgerEntry, DepositRequest, WithdrawalRequest
from .serializers import (
    LedgerEntrySerializer, DepositSerializer, DepositRequestSerializer,
    WithdrawalSerializer, WithdrawalRequestSerializer,
)


def get_balance(user):
    def net(account):
        agg = LedgerEntry.objects.filter(user=user, account=account).aggregate(
            credits=Sum('amount', filter=Q(direction='credit')),
            debits=Sum('amount', filter=Q(direction='debit')),
        )
        return (agg['credits'] or Decimal('0')) - (agg['debits'] or Decimal('0'))
    return {'cash': net('cash'), 'bonus': net('bonus'), 'pending': net('pending')}


class BalanceView(APIView):
    def get(self, request):
        return Response(get_balance(request.user))


class DepositView(APIView):
    def post(self, request):
        s = DepositSerializer(data=request.data, context={'request': request})
        s.is_valid(raise_exception=True)
        amount = s.validated_data['amount']
        method = s.validated_data['method']

        with transaction.atomic():
            dep = DepositRequest.objects.create(
                user=request.user,
                method=method,
                amount=amount,
                status='completed',
                provider_reference=f'SIM-{uuid.uuid4().hex[:8].upper()}',
                idempotency_key=str(uuid.uuid4()),
            )
            LedgerEntry.objects.create(
                user=request.user,
                account='cash',
                direction='credit',
                amount=amount,
                entry_type='deposit',
                reference=str(dep.id),
                idempotency_key=f'dep-{dep.id}',
            )

        return Response(DepositRequestSerializer(dep).data, status=status.HTTP_201_CREATED)


class WithdrawView(APIView):
    def post(self, request):
        s = WithdrawalSerializer(data=request.data, context={'request': request})
        s.is_valid(raise_exception=True)
        amount = s.validated_data['amount']
        balance = get_balance(request.user)

        if balance['cash'] < amount:
            return Response({'detail': 'Insufficient cash balance.'}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            wr = WithdrawalRequest.objects.create(
                user=request.user,
                method=s.validated_data['method'],
                amount=amount,
                destination_number=s.validated_data['destination_number'],
                status='completed',
                provider_reference=f'WD-{uuid.uuid4().hex[:8].upper()}',
                idempotency_key=str(uuid.uuid4()),
            )
            LedgerEntry.objects.create(
                user=request.user,
                account='cash',
                direction='debit',
                amount=amount,
                entry_type='withdrawal',
                reference=str(wr.id),
                idempotency_key=f'wd-{wr.id}',
            )

        return Response(WithdrawalRequestSerializer(wr).data, status=status.HTTP_201_CREATED)


class TransactionHistoryView(generics.ListAPIView):
    serializer_class = LedgerEntrySerializer

    def get_queryset(self):
        qs = LedgerEntry.objects.filter(user=self.request.user)
        entry_type = self.request.query_params.get('type')
        if entry_type:
            qs = qs.filter(entry_type=entry_type)
        return qs
