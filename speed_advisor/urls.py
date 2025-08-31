from django.contrib import admin
from django.urls import path, include
from .views import dashboard


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("location.urls")),
    path("api/", include("speed_limits.urls")),
    path("api/", include("alerts.urls")),


    path("dashboard", dashboard, name="dashboard"),
]
