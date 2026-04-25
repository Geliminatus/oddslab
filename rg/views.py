from django.utils import timezone
from datetime import timedelta
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import DepositLimit, SelfExclusion
from .serializers import DepositLimitSerializer, SelfExclusionSerializer

DURATION_DELTA = {
    '24h': timedelta(hours=24),
    '7d': timedelta(days=7),
    '30d': timedelta(days=30),
    '6m': timedelta(days=182),
    'indefinite': None,
}


class DepositLimitView(APIView):
    def get(self, request):
        limits = DepositLimit.objects.filter(user=request.user, effective_until__isnull=True)
        return Response(DepositLimitSerializer(limits, many=True).data)

    def post(self, request):
        s = DepositLimitSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        limit = DepositLimit.objects.create(user=request.user, **s.validated_data)
        return Response(DepositLimitSerializer(limit).data, status=status.HTTP_201_CREATED)


class SelfExclusionView(APIView):
    def get(self, request):
        excl = SelfExclusion.objects.filter(user=request.user, is_active=True).first()
        if excl:
            return Response(SelfExclusionSerializer(excl).data)
        return Response({'active': False})

    def post(self, request):
        duration = request.data.get('duration')
        if duration not in DURATION_DELTA:
            return Response({'detail': 'Invalid duration.'}, status=status.HTTP_400_BAD_REQUEST)

        now = timezone.now()
        delta = DURATION_DELTA[duration]
        ends_at = now + delta if delta else None

        excl = SelfExclusion.objects.create(
            user=request.user, duration=duration, ends_at=ends_at
        )
        user = request.user
        user.status = 'self_excluded'
        user.save(update_fields=['status'])
        return Response(SelfExclusionSerializer(excl).data, status=status.HTTP_201_CREATED)
