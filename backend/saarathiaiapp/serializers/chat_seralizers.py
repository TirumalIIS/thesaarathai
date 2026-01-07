from rest_framework import serializers


class ChatRequestSerializer(serializers.Serializer):
    """
    Basic payload for asking a question.
    `question` is required; chat/user fields are optional so clients can
    control conversation grouping and personalization.
    """

    question = serializers.CharField()
    chat_id = serializers.CharField(required=False, allow_blank=True)
    new_chat = serializers.BooleanField(required=False)
    user_id = serializers.CharField(required=False, allow_blank=True)
    user_info = serializers.DictField(required=False)
    language = serializers.CharField(required=False, allow_blank=True)

    def validate_question(self, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise serializers.ValidationError("Question cannot be empty.")
        return trimmed


class ChatResponseSerializer(serializers.Serializer):
    chat_id = serializers.CharField()
    answer = serializers.CharField()


class ChatHistoryQuerySerializer(serializers.Serializer):
    """
    Query params for fetching stored chat history.
    Filters are optional except for user_id, which scopes the lookup.
    """

    user_id = serializers.CharField()
    chat_id = serializers.CharField(required=False, allow_blank=True)



class ChatAttachmentRequestSerializer(serializers.Serializer):
    question = serializers.CharField(required=False, allow_blank=True)
    chat_id = serializers.CharField(required=False, allow_blank=True)
    new_chat = serializers.BooleanField(required=False)
    user_id = serializers.CharField(required=False, allow_blank=True)
    user_info = serializers.JSONField(required=False)
    language = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        question = (attrs.get("question") or "").strip()
        if question:
            attrs["question"] = question
        return attrs
