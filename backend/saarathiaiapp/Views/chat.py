# backend/Saarathiaiproject/Views/chat.py
import uuid
from collections import deque
from pathlib import Path
import sys
import traceback
from threading import Lock

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from firebase_admin import firestore

from ..serializers.chat_seralizers import ChatRequestSerializer, ChatResponseSerializer
from ..firebase_helpers import db
from .main import AppConfig, ChatBot
from .prompts import language_system_prompt


_LANGUAGE_LABELS = {
    "te": "Telugu",
    "telugu": "Telugu",
    "hi": "Hindi",
    "hindi": "Hindi",
    "en": "English",
    "english": "English",
}

_MAX_SESSION_MESSAGES = 10
_CHAT_HISTORY_LOCK = Lock()
_CHAT_HISTORY = {}


def _normalize_language_label(raw_language: str) -> str:
    key = (raw_language or "").strip().lower()
    if not key:
        return "unknown"
    return _LANGUAGE_LABELS.get(key, raw_language.strip())

def _get_latest_chat_id(user_id: str):
    if not user_id:
        return None

    try:
        docs = db.collection("ChatHistory").where("user_id", "==", user_id).stream()
    except Exception:
        return None

    latest_chat_id = None
    latest_created = None
    for doc in docs:
        data = doc.to_dict() or {}
        chat_id = data.get("chat_id")
        created_at = data.get("created_at")
        if not chat_id or not created_at:
            continue
        try:
            if latest_created is None or created_at > latest_created:
                latest_created = created_at
                latest_chat_id = chat_id
        except Exception:
            continue
    return latest_chat_id

def _get_session_history(chat_id: str):
    if not chat_id:
        return []
    with _CHAT_HISTORY_LOCK:
        history = _CHAT_HISTORY.get(chat_id)
        if not history:
            return []
        return list(history)

def _reset_session_history(chat_id: str):
    if not chat_id:
        return
    with _CHAT_HISTORY_LOCK:
        _CHAT_HISTORY[chat_id] = deque(maxlen=_MAX_SESSION_MESSAGES)

def _append_session_message(chat_id: str, role: str, content: str):
    if not chat_id or not content:
        return
    with _CHAT_HISTORY_LOCK:
        history = _CHAT_HISTORY.get(chat_id)
        if history is None:
            history = deque(maxlen=_MAX_SESSION_MESSAGES)
            _CHAT_HISTORY[chat_id] = history
        history.append({"role": role, "content": content})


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
        detected_language = _normalize_language_label(payload.get("language"))
        user_id = payload.get("user_id")
        chat_id = payload.get("chat_id")
        new_chat = payload.get("new_chat")
        if not chat_id:
            if new_chat:
                chat_id = str(uuid.uuid4())
            else:
                chat_id = _get_latest_chat_id(user_id) or str(uuid.uuid4())
        if new_chat:
            _reset_session_history(chat_id)
        user_info = payload.get("user_info") or {}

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
            system_prompt = language_system_prompt(detected_language, question)
            combined_question = f"{system_prompt}\n\nUser message: {question}"
            history = _get_session_history(chat_id)
            answer = bot.get_rag_response(combined_question, history=history)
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

        _append_session_message(chat_id, "user", question)
        _append_session_message(chat_id, "assistant", answer)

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
