from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers


class RouteRequestSerializer(serializers.Serializer):
    origin = serializers.CharField(max_length=200)
    destination = serializers.CharField(max_length=200)
    departure_time = serializers.DateTimeField()  # ISO 8601, e.g. 2026-12-11T06:00:00Z
    load_weight_lb = serializers.IntegerField(min_value=0, max_value=200_000)
    interval_miles = serializers.ChoiceField(choices=[10, 25, 50], required=False)

    def validate_departure_time(self, value):
        """The forecast API only covers about two weeks ahead, and nothing before today (UTC)."""
        now = timezone.now()
        start_of_today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        if value < start_of_today or value > now + timedelta(days=14):
            raise serializers.ValidationError(
                "Departure must be between today and 14 days from now (forecast range)."
            )
        return value
