from django.db import models

class DriverSession(models.Model):
    driver_id = models.CharField(max_length=64, blank=True, help_text="Logical driver identifier")
    start_time = models.DateTimeField(auto_now_add=True)
    end_time = models.DateTimeField(null=True, blank=True)
    total_alerts = models.IntegerField(default=0)

    def __str__(self):
        return f"Session {self.id} (driver={self.driver_id or 'anon'})"


class LocationRecord(models.Model):
    driver_session = models.ForeignKey(DriverSession, on_delete=models.CASCADE, related_name="locations")
    latitude = models.FloatField()
    longitude = models.FloatField()
    speed_kmh = models.FloatField(null=True, blank=True)  # from GPS
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["driver_session", "timestamp"]),
        ]

    def __str__(self):
        return f"{self.latitude:.5f},{self.longitude:.5f} @ {self.timestamp.isoformat()}"


class DrivingAlert(models.Model):
    location = models.ForeignKey(LocationRecord, on_delete=models.CASCADE, related_name="alerts")
    speed_limit = models.FloatField()
    alert_triggered = models.BooleanField(default=False)
    buffer_kmh = models.FloatField(default=5.0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Alert at {self.location} - {'OVERSPEED' if self.alert_triggered else 'SAFE'}"