import os
import tempfile
from typing import Optional, Tuple
import subprocess

import importlib
from rest_framework import status, serializers
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from ..serializers.VoiceToTextRequestSerializer import VoiceToTextRequestSerializer
  

_MODEL = None
_MODEL_NAME = "medium"


_LANGUAGE_ALIASES = {
    "telugu": "te",
    "te": "te",
}


def _normalize_language(raw_language: Optional[str]) -> Optional[str]:
    if not raw_language:
        return None
    key = raw_language.strip().lower()
    return _LANGUAGE_ALIASES.get(key, key)


def _get_whisper_model(model_name: str):
    global _MODEL, _MODEL_NAME
    try:
        whisper = importlib.import_module("whisper")
    except Exception as exc:
        raise RuntimeError(
            "Whisper import failed. Install OpenAI Whisper with "
            "`pip install openai-whisper` and ensure FFmpeg is on PATH."
        ) from exc
    if not hasattr(whisper, "load_model"):
        raise RuntimeError(
            "Installed 'whisper' package is not OpenAI Whisper. "
            "Uninstall the graphite 'whisper' package and install 'openai-whisper'."
        )
    if _MODEL is None or _MODEL_NAME != model_name:
        _MODEL = whisper.load_model(model_name)
        _MODEL_NAME = model_name
    return _MODEL


def _write_temp_audio(uploaded_file) -> Tuple[str, str]:
    _, ext = os.path.splitext(uploaded_file.name or "")
    suffix = ext if ext else ".tmp"
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        for chunk in uploaded_file.chunks():
            tmp.write(chunk)
        tmp.flush()
    finally:
        tmp.close()
    return tmp.name, suffix


# class VoiceToTextRequestSerializer(serializers.Serializer):
#     audio = serializers.FileField()
#     language = serializers.CharField(required=False, allow_blank=True)
#     task = serializers.ChoiceField(
#         required=False, choices=("transcribe", "translate"), default="transcribe"
#     )


class VoiceToTextAPIView(APIView):
    """
    POST /api/voice-to-text/
    Multipart form-data:
      - audio: audio file (wav/mp3/m4a/ogg/webm)
      - language: optional BCP-47 or ISO-639-1 language code
      - task: "transcribe" (default) or "translate"
    """

    parser_classes = (MultiPartParser, FormParser)

    # def post(self, request):
    #     serializer = VoiceToTextRequestSerializer(data=request.data)
    #     if not serializer.is_valid():
    #         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    #     uploaded_file = serializer.validated_data["audio"]
    #     language = (serializer.validated_data.get("language") or "").strip() or None
    #     task = serializer.validated_data.get("task") or "transcribe"

    #     tmp_path: Optional[str] = None
    #     try:
    #         tmp_path, _ = _write_temp_audio(uploaded_file)
    #         model_name = os.getenv("WHISPER_MODEL", "medium")
    #         model = _get_whisper_model(model_name)
    #         result = model.transcribe(tmp_path, language=language, task=task)
    #     except Exception as exc:
    #         return Response(
    #             {"error": f"Voice-to-text failed: {exc}"},
    #             status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    #         )
    #     finally:
    #         if tmp_path and os.path.exists(tmp_path):
    #             try:
    #                 os.remove(tmp_path)
    #             except Exception:
    #                 pass

    #     text = (result or {}).get("text", "").strip()
    #     response = {
    #         "text": text,
    #         "language": (result or {}).get("language"),
    #         "task": task,
    #         "model": os.getenv("WHISPER_MODEL", "medium"),
    #     }
    #     return Response(response, status=status.HTTP_200_OK)
    def post(self, request):
        serializer = VoiceToTextRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST) 
        print("Voice to text request received", )

        uploaded_file = serializer.validated_data["audio"]
        language = _normalize_language(serializer.validated_data.get("language"))
        task = serializer.validated_data.get("task") or "transcribe"
        tmp_path: Optional[str] = None
        wav_path: Optional[str] = None

        try:
            # 1?,???? Save uploaded audio to temp file
            tmp_path, _ = _write_temp_audio(uploaded_file)

            # Reject empty uploads
            if os.path.getsize(tmp_path) == 0:
                return Response(
                    {"error": "Uploaded audio file is empty"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # 2?,???? Convert audio to WAV (16kHz mono)
            wav_path = tmp_path + ".wav"
            ffmpeg_cmd = [
                "ffmpeg", "-y",
                "-i", tmp_path,
                "-ar", "16000",
                "-ac", "1",
                wav_path
            ]
            subprocess.run(
                ffmpeg_cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True
            )

            if not os.path.exists(wav_path) or os.path.getsize(wav_path) == 0:
                return Response(
                    {"error": "Audio contains no speech"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # 3?,???? Load Whisper model
            model_name = os.getenv("WHISPER_MODEL", "medium")
            model = _get_whisper_model(model_name)

            # 4?,???? Transcription (preserve user language)
            transcribe_kwargs = {
                "task": task

            }

            # Optional manual language override
            if language:
                print("Language checking", language)
                transcribe_kwargs["language"] = language

            result = model.transcribe(wav_path, **transcribe_kwargs)

        except Exception as exc:
            return Response(
                {"error": f"Voice-to-text failed: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        finally:
            # 5?,???? Cleanup temp files
            for path in (tmp_path, wav_path):
                if path and os.path.exists(path):
                    try:
                        os.remove(path)
                    except Exception:
                        pass

        # 6?,???? Response
        return Response(
            {
                "text": (result.get("text") or "").strip(),
                "language": language or result.get("language"),
                "task": task,
                "model": os.getenv("WHISPER_MODEL", "medium"),
            },
            status=status.HTTP_200_OK,
        )
     
    
