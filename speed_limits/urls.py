from django.urls import path
from .views import speed_limit_view

urlpatterns = [
    path("speed-limit", speed_limit_view, name="speed-limit"),
]
