from rest_framework import serializers
from .models import DriverSession, LocationRecord

class LocationInSerializer(serializers.Serializer):
    lat = serializers.FloatField()
    lon = serializers.FloatField()
    speed = serializers.FloatField(required=False, allow_null=True)
    session_id = serializers.IntegerField(required=False)
    driver_id = serializers.CharField(required=False, allow_blank=True)

class LocationOutSerializer(serializers.Serializer):
    session_id = serializers.IntegerField()
    accepted = serializers.BooleanField()

class DriverSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DriverSession
        fields = ["id", "driver_id", "start_time", "end_time", "total_alerts"]
