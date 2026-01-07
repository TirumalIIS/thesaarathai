import os
import uuid
import traceback
from pathlib import Path
from typing import List, Tuple
from django.conf import settings
from rest_framework import status, serializers
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from firebase_admin import firestore
from ..firebase_helpers import db
from .main import AppConfig, ChatBot
from .summarized import Summarized
from ..serializers.chat_seralizers import ChatAttachmentRequestSerializer

# class ChatAttachmentRequestSerializer(serializers.Serializer):
#     question = serializers.CharField(required=False, allow_blank=True)
#     chat_id = serializers.CharField(required=False, allow_blank=True)
#     user_id = serializers.CharField(required=False, allow_blank=True)
#     user_info = serializers.JSONField(required=False)

#     def validate(self, attrs):
#         question = (attrs.get("question") or "").strip()
#         if question:
#             attrs["question"] = question
#         return attrs


class ChatAttachmentAPIView(APIView):
    """
    POST /api/chat/attachments/
    Multipart form-data:
      - files: one or more files (images, pdf, doc/docx, txt)
      - question: optional chat question to pair with attachments
      - chat_id: optional conversation id
      - user_id: optional user id
      - user_info: optional JSON dict for personalization
    """

    parser_classes = (MultiPartParser, FormParser)

    def post(self, request):
        serializer = ChatAttachmentRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        payload = serializer.validated_data
        question = payload.get("question") or ""
        user_id = payload.get("user_id") or None
        chat_id = payload.get("chat_id")
        new_chat = payload.get("new_chat")
        if not chat_id:
            if new_chat:
                chat_id = str(uuid.uuid4())
            else:
                chat_id = self._get_latest_chat_id(user_id) or str(uuid.uuid4())
        user_info = payload.get("user_info") or {}

        uploaded_files = request.FILES.getlist("files") or request.FILES.getlist("file")
        if not uploaded_files:
            return Response(
                {"error": "No attachments received."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Hydrate profile if user_id was sent.
        if user_id:
            try:
                doc_ref = db.collection("User_DB").document(user_id)
                doc = doc_ref.get()
                if doc.exists:
                    stored = doc.to_dict() or {}
                    stored_info = stored.get("user_info") or {}
                    user_info = {**stored_info, **user_info}
            except Exception:
                traceback.print_exc()

        if user_id:
            user_info.setdefault("user_id", user_id)

        supported, rejected = self._split_supported_files(uploaded_files)
        if not supported:
            return Response(
                {"error": "Unsupported file type. Upload images, PDF, DOCX, or TXT files."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        base_dir = Path(settings.BASE_DIR) / "uploads" / "chat_attachments"
        target_dir = base_dir / (user_id or "anon") / chat_id
        os.makedirs(target_dir, exist_ok=True)

        summarizer = Summarized()
        attachment_metadata: List[dict] = []
        extracted_blocks: List[str] = []

        for uploaded_file in supported:
            stored_name, stored_path = self._store_file(uploaded_file, target_dir)
            content_type = (uploaded_file.content_type or "").lower()
            attachment_metadata.append(
                {
                    "original_name": uploaded_file.name,
                    "stored_name": stored_name,
                    "stored_path": str(stored_path),
                    "content_type": content_type,
                    "size": uploaded_file.size,
                }
            )

            try:
                uploaded_file.seek(0)
                text = self._extract_text(uploaded_file, content_type, summarizer)
                if text:
                    extracted_blocks.append(
                        self._format_attachment_block(uploaded_file.name, text)
                    )
                else:
                    extracted_blocks.append(
                        f"Attachment: {uploaded_file.name} (content not extracted)"
                    )
            except Exception:
                extracted_blocks.append(
                    f"Attachment: {uploaded_file.name} (content not extracted)"
                )

        if rejected:
            attachment_metadata.append(
                {"warning": f"{len(rejected)} file(s) were not supported and ignored."}
            )

        augmented_question = self._merge_question(question, extracted_blocks)

        try:
            working_dir = Path(__file__).resolve().parent
            config = AppConfig()
            bot = ChatBot(working_dir, config, user_info)
            answer = bot.get_rag_response(augmented_question or question)
        except FileNotFoundError as exc:
            traceback.print_exc()
            return Response(
                {"error": str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        except Exception as exc:
            traceback.print_exc()
            return Response(
                {"error": f"Chatbot failed: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        if user_id:
            try:
                db.collection("ChatHistory").add(
                    {
                        "user_id": user_id,
                        "chat_id": chat_id,
                        "question": question,
                        "answer": answer,
                        "user_info": user_info,
                        "attachments": attachment_metadata,
                        "created_at": firestore.SERVER_TIMESTAMP,
                    }
                )
            except Exception:
                traceback.print_exc()

        response = {
            "chat_id": chat_id,
            "answer": answer,
            "attachments": attachment_metadata,
        }
        return Response(response, status=status.HTTP_200_OK)

    def _get_latest_chat_id(self, user_id: str):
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

    def _split_supported_files(self, files: List) -> Tuple[List, List]:
        supported = []
        rejected = []
        for file in files:
            if self._is_supported_file(file):
                supported.append(file)
            else:
                rejected.append(file)
        return supported, rejected

    def _is_supported_file(self, uploaded_file) -> bool:
        name = (uploaded_file.name or "").lower()
        content_type = (uploaded_file.content_type or "").lower()
        if content_type.startswith("image/"):
            return True
        if name.endswith((".pdf", ".doc", ".docx", ".txt")):
            return True
        return content_type in {
            "application/pdf",
            "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "text/plain",
        }

    def _store_file(self, uploaded_file, target_dir: Path) -> Tuple[str, Path]:
        _, ext = os.path.splitext(uploaded_file.name or "")
        stored_name = f"{uuid.uuid4().hex}{ext}"
        stored_path = target_dir / stored_name
        with stored_path.open("wb") as handle:
            for chunk in uploaded_file.chunks():
                handle.write(chunk)
        return stored_name, stored_path

    def _extract_text(self, uploaded_file, content_type: str, summarizer: Summarized) -> str:
        name = (uploaded_file.name or "").lower()
        if content_type.startswith("image/"):
            return ""
        if name.endswith(".txt") or "text/plain" in content_type:
            data = uploaded_file.read()
            return data.decode("utf-8", errors="ignore")
        if name.endswith(".pdf") or "pdf" in content_type:
            return summarizer.extract_text_from_pdf(uploaded_file)
        if name.endswith(".docx") or "word" in content_type or name.endswith(".doc"):
            return summarizer.extract_text_from_docx(uploaded_file)
        return ""

    def _format_attachment_block(self, name: str, text: str) -> str:
        trimmed = text.strip()
        if not trimmed:
            return f"Attachment: {name} (empty)"
        snippet = trimmed[:4000]
        return f"Attachment: {name}\n{snippet}"

    def _merge_question(self, question: str, blocks: List[str]) -> str:
        if not blocks:
            return question
        payload = "\n\n".join(blocks)
        if question:
            return f"{question}\n\n{payload}"
        return payload
