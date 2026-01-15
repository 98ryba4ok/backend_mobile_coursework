from django.contrib import admin
from django.urls import path, include
from calculator.views import RootView, HealthCheckView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', RootView.as_view(), name='root'),
    path('health', HealthCheckView.as_view(), name='health'),
    path('api/', include('calculator.urls')),
]
