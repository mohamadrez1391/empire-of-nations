from django.urls import path
from . import views

app_name = "frontend"

urlpatterns = [
    path("", views.landing, name="landing"),
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("worlds/", views.worlds, name="worlds"),
    path("worlds/<int:world_id>/", views.world_detail, name="world_detail"),
    path("countries/", views.countries, name="countries"),
    path("countries/<int:country_id>/", views.country_detail, name="country_detail"),
    path("admin-panel/", views.admin_panel, name="admin_panel"),
]
