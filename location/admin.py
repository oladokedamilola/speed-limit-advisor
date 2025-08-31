from django.contrib import admin
from .models import DriverSession, LocationRecord

@admin.register(DriverSession)
class DriverSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "driver_id", "start_time", "end_time", "total_alerts")

@admin.register(LocationRecord)
class LocationRecordAdmin(admin.ModelAdmin):
    list_display = ("driver_session", "latitude", "longitude", "speed_kmh", "timestamp")
    list_filter = ("driver_session",)
