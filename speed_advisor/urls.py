from django.contrib import admin
from django.urls import path, include
from .views import *


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("location.urls")),
    path("api/", include("speed_limits.urls")),
    path("api/", include("alerts.urls")),

    path("", home, name="home"),
    path("about", about, name="about"),
    path("contact", contact, name="contact"),
    path("u/", include("users.urls")),

     # Dashboard / Overview
    path('dashboard/', dashboard_view, name='dashboard'),

    # Live Drive / Real-Time Alerts
    path('live-drive/', live_drive_view, name='live_drive'),

    # My Trips / Trip History
    path('trips/', trips_view, name='trips'),

    # Trip Detail / Replay
    path('trips/<int:trip_id>/', trip_detail_view, name='trip_detail'),

    # Settings / Profile
    path('settings/', settings_view, name='settings'),

    # Alerts Log
    path('alerts/', alerts_log_view, name='alerts_log'),

    # Statistics / Reports
    path('statistics/', statistics_view, name='statistics'),

    # Edit Profile
    path('edit-profile/', edit_profile, name='edit_profile'),

]
