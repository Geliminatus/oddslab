import uuid
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from sports.models import Selection
from wallet.models import LedgerEntry
from wallet.views import get_balance
from .models import Ticket, TicketLeg, Settlement
from .serializers import PlaceBetSerializer, TicketSerializer, CashoutSerializer


def _compute_combined_odds(selections):
    odds = Decimal('1')
    for s in selections:
        odds *= s.odds
    return odds


class PlaceBetView(APIView):
    def post(self, request):
        s = PlaceBetSerializer(data=request.data, context={'request': request})
        s.is_valid(raise_exception=True)

        stake = s.validated_data['stake']
        legs_data = s.validated_data['legs']
        odds_acceptance = s.validated_data['odds_acceptance']
        user = request.user

        selection_ids = [leg['selection_id'] for leg in legs_data]
        selections = {str(sel.id): sel for sel in Selection.objects.select_related('market__match').filter(id__in=selection_ids)}

        combined_odds = _compute_combined_odds(list(selections.values()))
        potential_return = (stake * combined_odds).quantize(Decimal('0.01'))
        slip_type = 'single' if len(selections) == 1 else 'accumulator'

        with transaction.atomic():
            ticket = Ticket.objects.create(
                user=user,
                slip_type=slip_type,
                total_stake=stake,
                potential_return=potential_return,
                odds_acceptance=odds_acceptance,
                idempotency_key=str(uuid.uuid4()),
            )

            for sel_id, sel in selections.items():
                TicketLeg.objects.create(
                    ticket=ticket,
                    match=sel.market.match,
                    market=sel.market,
                    selection=sel,
                    selection_name=sel.name,
                    market_name=sel.market.name,
                    match_name=str(sel.market.match),
                    odds_at_placement=sel.odds,
                )

            # Reserve stake from cash balance
            LedgerEntry.objects.create(
                user=user,
                account='cash',
                direction='debit',
                amount=stake,
                entry_type='stake',
                reference=str(ticket.id),
                idempotency_key=f'stake-{ticket.id}',
            )
            LedgerEntry.objects.create(
                user=user,
                account='pending',
                direction='credit',
                amount=potential_return,
                entry_type='stake',
                reference=str(ticket.id),
                idempotency_key=f'pending-{ticket.id}',
            )

        return Response(TicketSerializer(ticket).data, status=status.HTTP_201_CREATED)


class TicketListView(generics.ListAPIView):
    serializer_class = TicketSerializer

    def get_queryset(self):
        qs = Ticket.objects.filter(user=self.request.user).prefetch_related('legs')
        ticket_status = self.request.query_params.get('status')
        if ticket_status:
            qs = qs.filter(status=ticket_status)
        return qs


class TicketDetailView(generics.RetrieveAPIView):
    serializer_class = TicketSerializer
    lookup_field = 'id'

    def get_queryset(self):
        return Ticket.objects.filter(user=self.request.user).prefetch_related('legs')


class CashoutView(APIView):
    def post(self, request, id):
        try:
            ticket = Ticket.objects.get(id=id, user=request.user, status='open')
        except Ticket.DoesNotExist:
            return Response({'detail': 'Ticket not found or not eligible.'}, status=status.HTTP_404_NOT_FOUND)

        # Simulate offer — in production, derive from current odds
        offer = (ticket.total_stake * Decimal('1.1')).quantize(Decimal('0.01'))

        with transaction.atomic():
            ticket.status = 'cashed_out'
            ticket.actual_return = offer
            ticket.settled_at = timezone.now()
            ticket.save(update_fields=['status', 'actual_return', 'settled_at'])

            Settlement.objects.create(
                ticket=ticket,
                outcome='cashout',
                amount=offer,
                settled_by=str(request.user.id),
            )
            LedgerEntry.objects.create(
                user=request.user,
                account='cash',
                direction='credit',
                amount=offer,
                entry_type='cashout',
                reference=str(ticket.id),
                idempotency_key=f'cashout-{ticket.id}',
            )
            # Release pending
            LedgerEntry.objects.create(
                user=request.user,
                account='pending',
                direction='debit',
                amount=ticket.potential_return,
                entry_type='cashout',
                reference=str(ticket.id),
                idempotency_key=f'cashout-pending-{ticket.id}',
            )

        return Response(TicketSerializer(ticket).data)
