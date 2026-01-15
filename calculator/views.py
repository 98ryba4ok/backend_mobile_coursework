from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404

from .models import User, Calculation
from .serializers import (
    UserRegisterSerializer,
    UserLoginSerializer,
    UserSerializer,
    CalculationCreateSerializer,
    CalculationSerializer,
    TokenSerializer,
    StatisticsSerializer,
)
from .services import HASBLEDCalculator
from .gigachat_service import gigachat_service


class RootView(APIView):
    """Root endpoint"""
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            "message": "HAS-BLED Calculator API",
            "version": "1.0.0",
            "docs": "/docs"
        })


class HealthCheckView(APIView):
    """Health check endpoint"""
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"status": "healthy"})


class RegisterView(generics.CreateAPIView):
    """Register a new user"""
    permission_classes = [AllowAny]
    serializer_class = UserRegisterSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)

        # Check if user already exists
        if User.objects.filter(email=request.data.get('email')).exists():
            return Response(
                {"detail": "Email already registered"},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        user_serializer = UserSerializer(user)
        return Response(user_serializer.data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """Login user and return JWT token"""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {"detail": "Incorrect email or password"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)

        # Set custom claim to match FastAPI format
        refresh['sub'] = str(user.id)

        return Response({
            "access_token": str(refresh.access_token),
            "token_type": "bearer"
        })


class MeView(APIView):
    """Get current user information"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


class CalculationListCreateView(APIView):
    """List and create calculations"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get user's calculation history"""
        skip = int(request.query_params.get('skip', 0))
        limit = int(request.query_params.get('limit', 100))

        calculations = Calculation.objects.filter(user=request.user)[skip:skip + limit]
        total = Calculation.objects.filter(user=request.user).count()

        serializer = CalculationSerializer(calculations, many=True)
        return Response({
            "calculations": serializer.data,
            "total": total
        })

    def post(self, request):
        """Create a new HAS-BLED calculation"""
        serializer = CalculationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        factors = serializer.validated_data['factors']

        # Calculate score and risk
        calculator = HASBLEDCalculator()
        score, risk_level, risk_percentage = calculator.calculate(factors)

        # Generate interpretation using GigaChat
        interpretation = gigachat_service.generate_interpretation(
            factors=factors,
            score=score,
            risk_level=risk_level,
            risk_percentage=risk_percentage
        )

        # Save calculation
        calculation = Calculation.objects.create(
            user=request.user,
            factors=factors,
            total_score=score,
            risk_level=risk_level,
            risk_percentage=risk_percentage,
            interpretation=interpretation
        )

        response_serializer = CalculationSerializer(calculation)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


class CalculationDetailView(APIView):
    """Get or delete specific calculation"""
    permission_classes = [IsAuthenticated]

    def get(self, request, calculation_id):
        """Get specific calculation by ID"""
        calculation = get_object_or_404(
            Calculation,
            id=calculation_id,
            user=request.user
        )
        serializer = CalculationSerializer(calculation)
        return Response(serializer.data)

    def delete(self, request, calculation_id):
        """Delete a calculation"""
        calculation = get_object_or_404(
            Calculation,
            id=calculation_id,
            user=request.user
        )
        calculation.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class StatisticsView(APIView):
    """Get user's calculation statistics"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_calculations = Calculation.objects.filter(user=request.user)

        # Total calculations
        total = user_calculations.count()

        # Average score
        avg_score = user_calculations.aggregate(Avg('total_score'))['total_score__avg'] or 0.0

        # Risk distribution
        risk_counts = user_calculations.values('risk_level').annotate(count=Count('id'))
        risk_distribution = {
            "low": 0,
            "moderate": 0,
            "high": 0
        }
        for item in risk_counts:
            risk_distribution[item['risk_level']] = item['count']

        # Recent scores (last 10 for chart)
        recent_calcs = list(user_calculations.order_by('-created_at')[:10])
        recent_calcs.reverse()

        recent_scores = [calc.total_score for calc in recent_calcs]
        recent_dates = [calc.created_at.strftime("%d.%m") for calc in recent_calcs]

        data = {
            "total_calculations": total,
            "average_score": round(avg_score, 1),
            "risk_distribution": risk_distribution,
            "recent_scores": recent_scores,
            "recent_dates": recent_dates
        }

        serializer = StatisticsSerializer(data)
        return Response(serializer.data)
