import json
import os
import re
from typing import List, Optional

import docx
from PyPDF2 import PdfReader
from langchain_classic.chains.summarize import load_summarize_chain
from langchain_classic.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import ChatOpenAI
from rest_framework import status
from rest_framework import serializers
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.generics import GenericAPIView

from ..Views.prompts import generic_summary_prompt, personal_summary_prompt
from ..firebase_helpers import db


def _extract_point_list(text: str) -> List[str]:
    normalized = (text or "").strip()
    if not normalized:
        return []

    lines = [ln.strip() for ln in normalized.splitlines() if ln.strip()]

    heading_line = re.compile(r"^\*{0,2}.+?\*{0,2}\s*:?\s*$")
    bullet_prefix = re.compile(r"^(\*|-|•|\u2022)\s+")
    number_prefix = re.compile(r"^\(?\d{1,2}[\).\]]\s+")

    points: List[str] = []
    for line in lines:
        if heading_line.match(line) and len(line) <= 60:
            continue
        line = bullet_prefix.sub("", line)
        line = number_prefix.sub("", line)
        line = line.strip(" -•\t").strip()
        if not line:
            continue
        points.append(line)

    if len(points) >= 2:
        return points

    sentence_chunks = re.split(r"(?<=[.!?])\s+", normalized.replace("\n", " "))
    sentence_points = [s.strip() for s in sentence_chunks if s and s.strip()]
    return sentence_points[:8]


def _points_to_bullets(points: List[str]) -> str:
    cleaned = [p.strip() for p in (points or []) if p and p.strip()]
    return "\n".join(f"- {p}" for p in cleaned)


class Summarized:
    def extract_text_from_pdf(self, uploaded_file):
        """Extract text from a PDF file."""
        reader = PdfReader(uploaded_file)
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        return text

    def extract_text_from_docx(self, uploaded_file):
        """Extract text from DOCX."""
        document = docx.Document(uploaded_file)
        return "\n".join([p.text for p in document.paragraphs])

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        """Approximate token count; assumes ~4 characters per token."""
        return max(1, len(text) // 4)

    def _get_summary_llm(self, temperature: float = 0.2) -> ChatOpenAI:
        """
        Centralized LLM factory so the API and helper methods stay in sync.
        Reads the model name from SUMMARY_MODEL, falling back to gpt-4.1.
        """
        model_name = os.getenv("SUMMARY_MODEL", "gpt-4.1")
        return ChatOpenAI(model=model_name, temperature=temperature)

    def summarize_text(self, long_text: str):
        """Adaptive summarization with single-call shortcut for shorter docs."""
        if not long_text or not long_text.strip():
            return "No text provided to summarize."

        llm = self._get_summary_llm()
        approx_tokens = self._estimate_tokens(long_text)

        # Use a single request for shorter text to save latency + credits.
        if approx_tokens <= 5000:
            direct_prompt = f"""
                            You are SAARATHI, an efficient summarizer.
                            Summarize the following content into 5-8 concise bullet points.
                            Each bullet should be <= 20 words and capture a distinct key idea or actionable takeaway.
                            Return only the bullet points (no headings, no extra text).

                            Content:
                            {long_text}
                            """
            response = llm.invoke(direct_prompt)
            if hasattr(response, "text") and response.text:
                return response.text.strip()
            if isinstance(response.content, str):
                return response.content.strip()
            return str(response.content)

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=2000,
            chunk_overlap=200,
        )
        documents = splitter.create_documents([long_text])
        generic_prompt = generic_summary_prompt()
        map_prompt, combine_prompt = generic_prompt[0], generic_prompt[1]

        chain = load_summarize_chain(
            llm,
            chain_type="map_reduce",
            map_prompt=map_prompt,
            combine_prompt=combine_prompt,
            verbose=True,
        )

        return chain.run(documents)

    def personalize_summary(self, base_summary: str, user_info: Optional[dict] = None) -> str:
        """Adapt a base summary to the user's profile for a persona-style view."""
        profile = user_info or {}
        profile_fields = [
            ("first_name", "Name"),
            ("occupation", "Occupation"),
            ("interests", "Interests"),
            ("hobbies", "Hobbies"),
            ("goals", "Goals"),
            ("tone", "Preferred Tone"),
            ("location", "Location"),
        ]
        profile_lines = []
        for key, label in profile_fields:
            value = profile.get(key)
            if value:
                profile_lines.append(f"- {label}: {value}")
        profile_block = (
            "\n".join(profile_lines) or "No additional profile data provided."
        )
        persona_prompt = personal_summary_prompt(profile_block, base_summary)

        try:
            llm = self._get_summary_llm(temperature=0.3)
            response = llm.invoke(persona_prompt)
            if hasattr(response, "text") and response.text:
                return response.text.strip()
            if isinstance(response.content, str):
                return response.content.strip()
            return str(response.content)
        except Exception as e:
            return f"{base_summary}\n\nPersonalization unavailable: {e}"


class SummarizeRequestSerializer(serializers.Serializer):
    """Serializer used only for the browsable API form + validation."""

    file = serializers.FileField(required=False, allow_null=True)
    text = serializers.CharField(required=False, allow_blank=True)
    personalize = serializers.BooleanField(required=False, default=False)
    user_info = serializers.JSONField(required=False)
    uid = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)

    def validate(self, attrs):
        file_obj = attrs.get("file")
        text = attrs.get("text", "")
        if not file_obj and not text:
            raise serializers.ValidationError(
                "Provide 'text' or upload a PDF/DOCX file to summarize."
            )
        return attrs


class SummarizeAPIView(GenericAPIView):
    """
    POST /api/summarize/
    Accepts raw text or a PDF/DOCX upload and returns a summary.
    Optional personalization via `user_info` + `personalize=true`.
    """

    parser_classes = (MultiPartParser, FormParser)
    serializer_class = SummarizeRequestSerializer

    def post(self, request):
        summarizer = Summarized()

        # request.data already merges form + file parts when using MultiPartParser
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        text_input = serializer.validated_data.get("text", "") or ""
        uploaded_file = serializer.validated_data.get("file")
        user_info = serializer.validated_data.get("user_info") or {}
        personalize = serializer.validated_data.get("personalize", False)
        uid = (serializer.validated_data.get("uid") or "").strip()
        email = (serializer.validated_data.get("email") or "").strip().lower()

        # If user_info is not posted, try to pull it from Firestore using uid/email.
        if personalize and not user_info and (uid or email):
            fetched_profile = None
            try:
                doc = None
                if uid:
                    doc = db.collection("User_DB").document(uid).get()
                if (not doc or not doc.exists) and email:
                    matches = (
                        db.collection("User_DB")
                        .where("email", "==", email)
                        .limit(1)
                        .get()
                    )
                    if matches:
                        doc = matches[0]
                if doc and doc.exists:
                    stored = doc.to_dict() or {}
                    fetched_profile = stored.get("user_info") or stored
                    fetched_profile.pop("password", None)
            except Exception:
                fetched_profile = None

            if fetched_profile:
                user_info = fetched_profile

        if uploaded_file:
            file_name = uploaded_file.name.lower()
            content_type = (uploaded_file.content_type or "").lower()

            try:
                if file_name.endswith(".pdf") or "pdf" in content_type:
                    text_input = summarizer.extract_text_from_pdf(uploaded_file)
                elif file_name.endswith(".docx") or "word" in content_type:
                    text_input = summarizer.extract_text_from_docx(uploaded_file)
                else:
                    return Response(
                        {"error": "Unsupported file type. Upload a PDF or DOCX."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
            except Exception as e:
                return Response(
                    {"error": f"Could not read the uploaded file: {e}"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if not text_input or not text_input.strip():
            return Response(
                {"error": "Provide 'text' or upload a PDF/DOCX file to summarize."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            summary = summarizer.summarize_text(text_input)
        except Exception as e:
            return Response(
                {"error": f"Summarization failed: {e}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        response_data = {
            "summary": summary,
            "summary_points": _extract_point_list(summary),
            "token_estimate": summarizer._estimate_tokens(text_input),
        }
        response_data["summary"] = _points_to_bullets(response_data["summary_points"]) or summary

        if personalize:
            personalized = summarizer.personalize_summary(summary, user_info)
            response_data["personalized_summary_points"] = _extract_point_list(personalized)
            response_data["personalized_summary"] = (
                _points_to_bullets(response_data["personalized_summary_points"]) or personalized
            )

        return Response(response_data, status=status.HTTP_200_OK)
