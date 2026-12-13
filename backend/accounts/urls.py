"""URL patterns for accounts app."""
from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView
from . import views

urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('refresh/', views.RefreshTokenView.as_view(), name='token_refresh'),
    path('me/', views.MeView.as_view(), name='me'),
    path('me/password/', views.ChangePasswordView.as_view(), name='change_password'),
    path('me/stats/', views.UserStatsView.as_view(), name='user_stats'),
    path('me/language/', views.UpdateLanguageView.as_view(), name='update_language'),
    # Admin
    path('users/', views.AdminUserListView.as_view(), name='admin_user_list'),
    path('users/<int:pk>/', views.AdminUserDetailView.as_view(), name='admin_user_detail'),
    path('users/<int:pk>/superuser/', views.AdminToggleSuperuserView.as_view(), name='admin_toggle_superuser'),
    path('users/<int:pk>/active/', views.AdminToggleActiveView.as_view(), name='admin_toggle_active'),
]
