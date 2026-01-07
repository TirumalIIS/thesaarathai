# from rest_framework import serializers

# class VoiceToTextRequestSerializer(serializers.Serializer):
#     audio = serializers.FileField()
#     language = serializers.CharField(required=False, allow_blank=True)
#     task = serializers.ChoiceField(
#         required=False, choices=("transcribe", "translate"), default="transcribe"
#     )


from rest_framework import serializers

class VoiceToTextRequestSerializer(serializers.Serializer):
    audio = serializers.FileField()
    language = serializers.CharField(required=False, allow_blank=True)
    task = serializers.ChoiceField(
        required=False, choices=("transcribe", "translate"), default="transcribe"
    )
