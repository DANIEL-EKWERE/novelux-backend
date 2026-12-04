from django.urls import path

from . import investor

urlpatterns = [
    path('summary/',                    investor.summary),
    path('export.csv',                  investor.export_csv),
    path('returns/',                    investor.returns),
    path('stakes/',                     investor.stakes),
    path('stakes/<int:pk>/',            investor.stake_detail),
    path('stakes/<int:pk>/payouts/',    investor.stake_payout),
]
