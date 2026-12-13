from django.shortcuts import render
from django.conf import settings


def landing(request):
    return render(request, "frontend/landing.html", {
        "api_base_url": settings.API_BASE_URL,
    })


def login_view(request):
    return render(request, "frontend/login.html", {
        "api_base_url": settings.API_BASE_URL,
    })


def register_view(request):
    return render(request, "frontend/register.html", {
        "api_base_url": settings.API_BASE_URL,
    })


def dashboard(request):
    return render(request, "frontend/dashboard.html", {
        "api_base_url": settings.API_BASE_URL,
    })


def worlds(request):
    return render(request, "frontend/worlds.html", {
        "api_base_url": settings.API_BASE_URL,
    })


def world_detail(request, world_id):
    return render(request, "frontend/world_detail.html", {
        "api_base_url": settings.API_BASE_URL,
        "world_id": world_id,
    })


def countries(request):
    return render(request, "frontend/countries.html", {
        "api_base_url": settings.API_BASE_URL,
    })


def country_detail(request, country_id):
    return render(request, "frontend/country_detail.html", {
        "api_base_url": settings.API_BASE_URL,
        "country_id": country_id,
    })


def admin_panel(request):
    return render(request, "frontend/admin_panel.html", {
        "api_base_url": settings.API_BASE_URL,
    })
