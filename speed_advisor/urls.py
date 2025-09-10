from django.contrib import admin
from django.urls import path, include
from .views import *
from django.conf import settings
from django.conf.urls.static import static
from speed_limits import views
urlpatterns = [
    path("admin/", admin.site.urls),
    path("location/", include("location.urls")),
    path("api/", include("speed_limits.urls")),
    path("api/", include("alerts.urls")),

    path("api/get-speed-limit/", views.get_speed_limit, name="get_speed_limit"),

    path("", home, name="home"),
    path("about", about, name="about"),
    path("contact", contact, name="contact"),
    path("terms", terms, name="terms"),
    path("privacy", privacy, name="privacy"),
    path("u/", include("users.urls")),

     # Dashboard / Overview
    path('dashboard/', dashboard_view, name='dashboard'),

    # Live Drive / Real-Time Alerts
    path('live-drive/', live_drive_view, name='live_drive'),
    path('drive-simulation/', drive_simulation, name='drive_simulation'),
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

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)