from rest_framework import serializers
from zoneinfo import available_timezones

TIMEZONE_CHOICES = [(tz, tz) for tz in sorted(available_timezones())] 

class userdetailsserializers(serializers.Serializer):
    uid=serializers.CharField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    # dob = serializers.DateField(required=False, allow_null=True,allow_blank=True)
    dob = serializers.DateField()
    goals = serializers.CharField()
    hobbies = serializers.CharField()
    interests = serializers.CharField()
    # location = serializers.CharField(required=False, allow_blank=True)
    # mobile = serializers.CharField(required=False, allow_blank=True) 
    location = serializers.CharField()
    mobile = serializers.CharField()
    occupation = serializers.CharField()
    tone = serializers.CharField()
    timezone = serializers.ChoiceField(choices=TIMEZONE_CHOICES) 
    # is_first_user=serializers.BooleanField(default=True)
