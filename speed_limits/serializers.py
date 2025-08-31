from rest_framework import serializers

class SpeedLimitResponseSerializer(serializers.Serializer):
    road_name = serializers.CharField(allow_blank=True)
    speed_limit = serializers.IntegerField(allow_null=True)
    source = serializers.CharField()
    cached = serializers.BooleanField()
    way_id = serializers.IntegerField(required=False)
