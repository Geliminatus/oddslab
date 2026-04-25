from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from .models import User
from .serializers import RegisterSerializer, UserSerializer, UserProfileSerializer, VerifyOtpSerializer, KycCaseSerializer


class RegisterView(generics.CreateAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer

    def create(self, request, *args, **kwargs):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = s.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            'user': UserSerializer(user).data,
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        }, status=status.HTTP_201_CREATED)


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return UserProfileSerializer
        return UserSerializer

    def update(self, request, *args, **kwargs):
        profile = request.user.profile
        s = UserProfileSerializer(profile, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
        return Response(UserSerializer(request.user).data)


class VerifyOtpView(APIView):
    def post(self, request):
        s = VerifyOtpSerializer(data=request.data, context={'request': request})
        s.is_valid(raise_exception=True)
        otp = s.validated_data['otp']
        purpose = s.validated_data['purpose']
        otp.used = True
        otp.save(update_fields=['used'])
        user = request.user
        if purpose == 'phone':
            user.phone_verified = True
        else:
            user.email_verified = True
        if user.phone_verified and user.email_verified and user.kyc_tier < 1:
            user.kyc_tier = 1
        user.save(update_fields=['phone_verified', 'email_verified', 'kyc_tier'])
        return Response({'detail': f'{purpose} verified.', 'kyc_tier': user.kyc_tier})


class KycCaseListView(generics.ListAPIView):
    serializer_class = KycCaseSerializer

    def get_queryset(self):
        return self.request.user.kyc_cases.all()


class InitiateKycView(APIView):
    def post(self, request):
        from .models import KycCase
        case = KycCase.objects.create(user=request.user)
        return Response(KycCaseSerializer(case).data, status=status.HTTP_201_CREATED)
