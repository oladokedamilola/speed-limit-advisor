from django.urls import path
from .views import ingest_location

urlpatterns = [
    path("location", ingest_location, name="location"),
]
