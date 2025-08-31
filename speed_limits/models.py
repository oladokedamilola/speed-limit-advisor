from django.db import models

class RoadSegment(models.Model):
    # OSM way_id is a stable handle to a road segment
    way_id = models.BigIntegerField(unique=True)
    name = models.CharField(max_length=255, blank=True)
    # optional: lightweight bbox or geom text for prototype
    bbox = models.JSONField(null=True, blank=True)
    default_speed_limit = models.IntegerField(null=True, blank=True)  # km/h

    def __str__(self):
        return f"{self.name or 'Unnamed'} (way {self.way_id})"


class SpeedLimitRecord(models.Model):
    SOURCE_CHOICES = [
        ("OSM_MAXSPEED", "OSM maxspeed tag"),
        ("DEFAULT_RULE", "Default country rule"),
        ("MANUAL", "Manual"),
    ]
    road_segment = models.ForeignKey(RoadSegment, null=True, blank=True, on_delete=models.SET_NULL)
    road_name = models.CharField(max_length=255, blank=True)
    way_id = models.BigIntegerField(null=True, blank=True)
    lat = models.FloatField()
    lon = models.FloatField()
    limit_value = models.IntegerField(help_text="km/h")
    source = models.CharField(max_length=32, choices=SOURCE_CHOICES)
    retrieved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["lat", "lon"]),
            models.Index(fields=["way_id"]),
        ]

    def __str__(self):
        return f"{self.limit_value} km/h @ ({self.lat:.5f},{self.lon:.5f})"
