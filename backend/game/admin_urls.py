"""Admin API URL patterns."""
from django.urls import path
from . import admin_views

urlpatterns = [
    path('login/', admin_views.AdminLoginView.as_view()),
    path('stats/', admin_views.AdminStatsView.as_view()),
    path('users/', admin_views.AdminUsersView.as_view()),
    path('events/', admin_views.AdminEventsView.as_view()),
    path('countries/premade/', admin_views.AdminPremadeCountriesView.as_view()),
    path('worlds/', admin_views.AdminWorldListView.as_view()),
    path('worlds/<int:pk>/', admin_views.AdminWorldDetailView.as_view()),
    path('worlds/<int:pk>/countries/', admin_views.AdminWorldCountriesView.as_view()),
    path('worlds/<int:pk>/countries/bulk/', admin_views.AdminBulkCreateCountriesView.as_view()),
    path('worlds/<int:pk>/countries/<int:cid>/', admin_views.AdminCountryDetailView.as_view()),
    path('worlds/<int:pk>/advance/', admin_views.AdminAdvanceWorldView.as_view()),
    path('worlds/<int:pk>/set-winner/', admin_views.AdminSetWinnerView.as_view()),
    path('worlds/<int:pk>/reset/', admin_views.AdminResetWorldView.as_view()),
    # Military Equipment
    path('equipment/', admin_views.AdminEquipmentListView.as_view(), name='admin_equipment_list'),
    path('equipment/<int:pk>/', admin_views.AdminEquipmentDetailView.as_view(), name='admin_equipment_detail'),
    path('equipment/bulk/', admin_views.AdminBulkCreateEquipmentView.as_view(), name='admin_equipment_bulk'),
]
