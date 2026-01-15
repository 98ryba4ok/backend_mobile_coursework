from django.urls import path
from .views import (
    RegisterView,
    LoginView,
    MeView,
    CalculationListCreateView,
    CalculationDetailView,
    StatisticsView,
)

urlpatterns = [
    # Auth endpoints
    path('auth/register', RegisterView.as_view(), name='register'),
    path('auth/login', LoginView.as_view(), name='login'),
    path('auth/me', MeView.as_view(), name='me'),

    # Calculation endpoints
    path('calculations', CalculationListCreateView.as_view(), name='calculations'),
    path('calculations/', CalculationListCreateView.as_view(), name='calculations-slash'),
    path('calculations/statistics', StatisticsView.as_view(), name='statistics'),
    path('calculations/statistics/', StatisticsView.as_view(), name='statistics-slash'),
    path('calculations/<uuid:calculation_id>', CalculationDetailView.as_view(), name='calculation-detail'),
    path('calculations/<uuid:calculation_id>/', CalculationDetailView.as_view(), name='calculation-detail-slash'),
]
