# location/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('update_location/', views.update_location, name='update_location'),
    path('report-location/<int:session_id>/', views.report_location, name='report_location'),
    path('save_alert/', views.save_alert, name='save_alert'),
    path('get_speed_limit/', views.get_speed_limit, name='get_speed_limit'),
    path('end_session/<int:session_id>/', views.end_session, name='end_session'),
    path('end-session/<int:session_id>/', views.end_session, name='end_session_alias'),
]