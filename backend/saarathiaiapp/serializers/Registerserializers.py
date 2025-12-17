# from rest_framework import serializers

# class RegisterSerializer(serializers.Serializer):
#     email = serializers.EmailField()
#     password = serializers.CharField(write_only=True, min_length=6)
#     confirm_Password = serializers.CharField(required=False)

from rest_framework import serializers

class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=6)
    confirm_Password = serializers.CharField(write_only=True, min_length=6)

    def validate(self, data):
        if data['password'] != data['confirm_Password']:
            raise serializers.ValidationError("Password and Confirm Password do not match.")
        return data
