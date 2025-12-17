# backend/Saarathiaiproject/Views/chat.py
import uuid
from pathlib import Path
import sys
import traceback

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from firebase_admin import firestore

from ..serializers.chat_seralizers import ChatRequestSerializer, ChatResponseSerializer
from ..firebase_helpers import db
from .main import AppConfig, ChatBot


class PostChatView(APIView):
    """
    Simple RAG chat endpoint.
    POST body: {"question": "...", "chat_id": "optional", "user_id": "optional", "user_info": {...}}
    Returns: {"chat_id": "<conversation id>", "answer": "<model reply>"}
    """

    def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        payload = serializer.validated_data
        question = payload["question"]
        chat_id = payload.get("chat_id") or str(uuid.uuid4())
        user_info = payload.get("user_info") or {}
        user_id = payload.get("user_id")

        # Try to hydrate personalization data from Firestore if a user_id was sent.
        if user_id:
            try:
                print(f"Uid testing information {user_id}", file=sys.stderr)
                doc_ref = db.collection("User_DB").document(user_id)
                print(f"Checking document: User_DB/{user_id}", file=sys.stderr)
                doc = doc_ref.get()
                if doc.exists:
                    stored = doc.to_dict() or {}
                    print(f"User data: {stored}", file=sys.stderr)
                    stored_info = stored.get("user_info") or {}
                    # Request body wins if both provide the same field.
                    user_info = {**stored_info, **user_info}
                else:
                    print("User document does not exist", file=sys.stderr)
            except Exception:
                # Best-effort; keep going with whatever we have.
                traceback.print_exc()

        # Keep user context consistent for personalization/memory routing.
        if user_id:
            user_info.setdefault("user_id", user_id)

        print(f"user profile {user_info}", file=sys.stderr)

        try:
            working_dir = Path(__file__).resolve().parent
            config = AppConfig()
            bot = ChatBot(working_dir, config, user_info)
            answer = bot.get_rag_response(question)
        except FileNotFoundError as exc:
            print("Chat FileNotFoundError:", exc, file=sys.stderr)
            traceback.print_exc()
            return Response(
                {"error": str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        except Exception as exc:  # Catch unexpected runtime errors
            print("Chat Exception:", exc, file=sys.stderr)
            traceback.print_exc()
            return Response(
                {"error": f"Chatbot failed: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        response = ChatResponseSerializer({"chat_id": chat_id, "answer": answer})

        # Best-effort persistence so we can later fetch a user's chat history.
        if user_id:
            try:
                db.collection("ChatHistory").add(
                    {
                        "user_id": user_id,
                        "chat_id": chat_id,
                        "question": question,
                        "answer": answer,
                        "user_info": user_info,
                        "created_at": firestore.SERVER_TIMESTAMP,
                    }
                )
            except Exception:
                # Do not block the response if logging fails.
                traceback.print_exc()

        return Response(response.data, status=status.HTTP_200_OK)
