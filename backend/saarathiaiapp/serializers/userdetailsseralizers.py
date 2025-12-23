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


class UserDetailsUpdateSerializer(serializers.Serializer):
    uid = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)

    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)
    dob = serializers.DateField(required=False, allow_null=True)
    goals = serializers.CharField(required=False, allow_blank=True)
    hobbies = serializers.CharField(required=False, allow_blank=True)
    interests = serializers.CharField(required=False, allow_blank=True)
    location = serializers.CharField(required=False, allow_blank=True)
    mobile = serializers.CharField(required=False, allow_blank=True)
    occupation = serializers.CharField(required=False, allow_blank=True)
    tone = serializers.CharField(required=False, allow_blank=True)
    timezone = serializers.ChoiceField(choices=TIMEZONE_CHOICES, required=False)


# http://localhost:8000/api/register/
# {
#     "email": "dummytesting@gmail.com",
#     "password":"123456789",
#     "confirm_Password":"123456789"
# }
