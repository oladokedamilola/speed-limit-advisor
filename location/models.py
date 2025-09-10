# location/models.py
from django.db import models


class SpeedLimitCache(models.Model):
    lat = models.FloatField()
    lon = models.FloatField()
    speed_limit = models.IntegerField(default=50)  # km/h
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['lat', 'lon']),
        ]

from django.db.models import Max
import math

from django.db import models
from django.db.models import Max
import math
from django.utils import timezone

def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    """
    # Convert decimal degrees to radians 
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    
    # Haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a)) 
    r = 6371000  # Radius of earth in meters
    return c * r

class DriverSession(models.Model):
    driver_id = models.CharField(max_length=64, blank=True, help_text="Logical driver identifier")
    start_time = models.DateTimeField(auto_now_add=True)
    end_time = models.DateTimeField(null=True, blank=True)
    total_alerts = models.IntegerField(default=0)
    active = models.BooleanField(default=True)
    total_distance = models.FloatField(default=0.0)
    max_speed = models.FloatField(default=0.0)

    def save(self, *args, **kwargs):
        # First save the instance to get a primary key if it's new
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        # Only perform calculations if the instance already exists in DB
        if not is_new:
            # Auto-calculate distance when session is completed
            if self.end_time and not self.total_distance:
                locations = self.locations.order_by('timestamp')
                total_distance = 0
                if len(locations) > 1:
                    for i in range(1, len(locations)):
                        prev_loc = locations[i-1]
                        curr_loc = locations[i]
                        distance = haversine_distance(
                            prev_loc.latitude, prev_loc.longitude,
                            curr_loc.latitude, curr_loc.longitude
                        )
                        total_distance += distance
                self.total_distance = total_distance / 1000  # Convert to km
                # Save again to update the distance without recursion
                super().save(update_fields=['total_distance'])
            
            # Auto-calculate max speed
            if not self.max_speed:
                max_speed = self.locations.aggregate(max_speed=Max('speed_kmh'))['max_speed'] or 0
                self.max_speed = max_speed
                # Save again to update the max speed without recursion
                super().save(update_fields=['max_speed'])

    def __str__(self):
        return f"Session {self.id} (driver={self.driver_id or 'anon'})"

class LocationRecord(models.Model):
    driver_session = models.ForeignKey(DriverSession, on_delete=models.CASCADE, related_name="locations")
    latitude = models.FloatField()
    longitude = models.FloatField()
    speed_kmh = models.FloatField(null=True, blank=True)  # from GPS
    heading_deg = models.FloatField(null=True, blank=True)  # new field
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


# from django.contrib.gis.db import models as geomodels

# class RoadSegment(geomodels.Model):
#     name = models.CharField(max_length=255)
#     speed_limit = models.FloatField()  # in km/h
#     geometry = geomodels.LineStringField()  # GIS geometry of the road segment

#     def __str__(self):
#         return f"{self.name} - {self.speed_limit} km/h"
