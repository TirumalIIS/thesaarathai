from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ..firebase_helpers import db
from ..serializers.chat_seralizers import ChatHistoryQuerySerializer


class ChatHistoryView(APIView):
    """
    Fetch stored chat messages for a given user.
    Optional chat_id further narrows the results to one conversation thread.
    """

    def get(self, request):
        # Accept either query params (preferred for GET) or JSON body for convenience.
        payload = request.query_params.dict()
        if not payload:
            payload = request.data

        serializer = ChatHistoryQuerySerializer(data=payload)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        filters = serializer.validated_data
        user_id = filters["user_id"]
        chat_id = filters.get("chat_id")

        try:
            query = db.collection("ChatHistory").where("user_id", "==", user_id)
            if chat_id:
                query = query.where("chat_id", "==", chat_id)

            docs = query.stream()
            history = []
            for doc in docs:
                data = doc.to_dict() or {}
                record = {
                    "id": doc.id,
                    "user_id": data.get("user_id"),
                    "chat_id": data.get("chat_id"),
                    "question": data.get("question"),
                    "answer": data.get("answer"),
                    "user_info": data.get("user_info"),
                }
                created_at = data.get("created_at")
                if hasattr(created_at, "isoformat"):
                    record["created_at"] = created_at.isoformat()
                history.append(record)

            # Sort on client to avoid Firestore index requirements for order_by.
            history.sort(key=lambda r: r.get("created_at") or "")
            return Response({"history": history}, status=status.HTTP_200_OK)
        except Exception as exc:
            return Response({"error": str(exc)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
