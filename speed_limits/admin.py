from django.contrib import admin
from .models import RoadSegment, SpeedLimitRecord

@admin.register(RoadSegment)
class RoadSegmentAdmin(admin.ModelAdmin):
    list_display = ("way_id", "name", "default_speed_limit")

@admin.register(SpeedLimitRecord)
class SpeedLimitRecordAdmin(admin.ModelAdmin):
    list_display = ("limit_value", "source", "road_name", "way_id", "retrieved_at")
    list_filter = ("source",)
    search_fields = ("road_name", "way_id")
