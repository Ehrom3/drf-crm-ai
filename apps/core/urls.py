from django.urls import path

from apps.core.views import DashboardView

urlpatterns = [
    path('analytics/dashboard/', DashboardView.as_view(), name='dashboard'),
]
