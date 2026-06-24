from django.urls import path
from . import views

urlpatterns = [
    # General dashboard views mapping the tab parameter state
    path('', views.repairman_dashboard, name='home_dashboard'),
    path('garage/dashboard/', views.repairman_dashboard, name='repairman_dashboard'),
    
    # Simple actionable task updates execution pipeline
    path('garage/resolve/<int:alert_id>/', views.quick_resolve_part, name='quick_resolve_part'),
]