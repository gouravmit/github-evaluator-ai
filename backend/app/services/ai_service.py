from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import Any

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from backend.app.models.schemas import ExtractedFeatures, GitHubRepository, Persona
from backend.app.services.config import Settings

PERSONA_PROMPTS: dict[Persona, str] = {
    "faang": (
        "Emphasize engineering rigor, scalability, depth of architecture, consistency, "
        "maintainability, and signs of collaboration readiness."
    ),
    "startup": (
        "Emphasize product-minded execution, speed of shipping, ability to demo work, "
        "breadth across the stack, and practical ownership."
    ),
    "ai_lab": (
        "Emphasize research depth, experimentation signals, architecture clarity, "
        "technical communication, and evidence of complex systems thinking."
    ),
}

SCORE_KEYS = (
    "activity",
    "project_quality",
    "architecture_depth",
    "presentation",
    "community",
)
FALLBACK_MODEL = "gemini-2.5-flash-lite"
JSON_SCHEMA_DESCRIPTION = (
    '{"scores":{"activity":number,"project_quality":number,"architecture_depth":number,'
    '"presentation":number,"community":number},'
    '"overall_score":number,"verdict":"HIRE"|"MAYBE"|"NO","confidence":number,'
    '"strengths":string[],"red_flags":string[],"improvements":string[]}'
)

logger = logging.getLogger(__name__)
CODE_FENCE_PATTERN = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


class AIReviewServiceError(Exception):
    def __init__(self, detail: str, status_code: int = 500) -> None:
        self.detail = detail
        self.status_code = status_code
        super().__init__(detail)


class AIReviewService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = (
            genai.Client(
                api_key=settings.gemini_api_key,
                http_options=types.HttpOptions(api_version="v1"),
            )
            if settings.gemini_api_key
            else None
        )
        logger.info(
            "AIReviewService initialized for Gemini with model=%s fallback_model=%s api_version=v1 api_key=%s",
            settings.gemini_model,
            FALLBACK_MODEL,
            self._mask_secret(settings.gemini_api_key),
        )

    async def evaluate(
        self,
        *,
        features: ExtractedFeatures,
        featured_repositories: list[GitHubRepository],
        persona: Persona,
    ) -> dict:
        self._ensure_client()

        prompt = self._build_prompt(
            features=features,
            featured_repositories=featured_repositories,
            persona=persona,
        )

        max_attempts = max(1, self.settings.llm_max_attempts)
        last_error: Exception | None = None
        candidate_models = self._candidate_models()

        for attempt in range(1, max_attempts + 1):
            for index, model_name in enumerate(candidate_models):
                try:
                    response = await asyncio.wait_for(
                        asyncio.to_thread(
                            self.client.models.generate_content,
                            model=model_name,
                            contents=prompt,
                        ),
                        timeout=self.settings.request_timeout_seconds,
                    )
                    raw_text = self._extract_response_text(response)
                    raw_dump = self._safe_response_dump(response)

                    logger.info(
                        "Raw Gemini response on attempt %s/%s using model=%s for persona=%s: %s",
                        attempt,
                        max_attempts,
                        model_name,
                        persona,
                        raw_text,
                    )
                    logger.debug(
                        "Gemini response metadata on attempt %s/%s using model=%s for persona=%s: %s",
                        attempt,
                        max_attempts,
                        model_name,
                        persona,
                        raw_dump,
                    )

                    return self._parse_response(raw_text)
                except Exception as exc:
                    last_error = exc
                    logger.exception(
                        "Gemini evaluation attempt %s/%s failed with model=%s for persona=%s",
                        attempt,
                        max_attempts,
                        model_name,
                        persona,
                    )

                    if self._should_try_fallback_model(exc, index, candidate_models):
                        logger.warning(
                            "Primary Gemini model failed with a model-availability error. "
                            "Trying fallback model=%s.",
                            candidate_models[index + 1],
                        )
                        continue

                    break

            if attempt < max_attempts:
                await asyncio.sleep(self.settings.llm_retry_delay_seconds)

        raise self._build_terminal_error(last_error, max_attempts, candidate_models)

    @staticmethod
    def _clean_excerpt(readme_content: str | None) -> str:
        if not readme_content:
            return ""
        compact = " ".join(readme_content.split())
        return compact[:1400]

    def _build_prompt(
        self,
        *,
        features: ExtractedFeatures,
        featured_repositories: list[GitHubRepository],
        persona: Persona,
    ) -> str:
        repository_context = [
            {
                "name": repository.name,
                "description": repository.description,
                "stars": repository.stars,
                "forks": repository.forks,
                "primary_language": repository.primary_language,
                "last_updated": repository.last_updated.isoformat(),
                "readme_excerpt": self._clean_excerpt(repository.readme_content),
            }
            for repository in featured_repositories
        ]

        return (
            "You are a senior engineering hiring panel evaluating a GitHub profile.\n"
            f"Persona: {persona}\n"
            f"Persona guidance: {PERSONA_PROMPTS[persona]}\n"
            "Use only the evidence below and score the developer fairly.\n"
            "All numeric scores must be between 0 and 10.\n"
            f"Return JSON matching exactly this schema: {JSON_SCHEMA_DESCRIPTION}\n"
            "Evaluation evidence:\n"
            f"{json.dumps({'features': features.model_dump(), 'featured_repositories': repository_context}, indent=2)}\n"
            "Return ONLY valid JSON. No markdown. No explanation."
        )

    def _ensure_client(self) -> None:
        if self.client is not None:
            return

        logger.error(
            "Gemini API key is missing. Check .env loading. model=%s api_key=%s",
            self.settings.gemini_model,
            self._mask_secret(self.settings.gemini_api_key),
        )
        raise AIReviewServiceError(
            "GEMINI_API_KEY is not configured. Check your .env file and restart the backend.",
            status_code=500,
        )

    def _extract_response_text(self, response: Any) -> str:
        try:
            text = getattr(response, "text", None)
        except Exception as exc:
            logger.warning("Gemini response.text accessor failed: %s", exc)
            text = None

        if isinstance(text, str) and text.strip():
            return text

        candidates = getattr(response, "candidates", None) or []
        parts_text: list[str] = []

        for candidate in candidates:
            content = getattr(candidate, "content", None)
            parts = getattr(content, "parts", None) or []
            for part in parts:
                part_text = getattr(part, "text", None)
                if isinstance(part_text, str) and part_text.strip():
                    parts_text.append(part_text)

        joined = "".join(parts_text).strip()
        if joined:
            return joined

        prompt_feedback = getattr(response, "prompt_feedback", None)
        finish_reasons = [str(getattr(candidate, "finish_reason", "")) for candidate in candidates]
        raise AIReviewServiceError(
            "Gemini returned no text content. "
            f"Finish reasons: {finish_reasons or ['unknown']}. Prompt feedback: {prompt_feedback!s}",
            status_code=500,
        )

    def _parse_response(self, raw_content: str) -> dict:
        cleaned_response = self._sanitize_json_response(raw_content)

        try:
            parsed = json.loads(cleaned_response)
        except json.JSONDecodeError:
            extracted_object = self._extract_json_object(cleaned_response)
            if extracted_object:
                try:
                    parsed = json.loads(extracted_object)
                except json.JSONDecodeError as exc:
                    raise AIReviewServiceError(
                        "Gemini returned invalid JSON after cleanup. Check backend logs for the raw model output.",
                        status_code=500,
                    ) from exc
            else:
                raise AIReviewServiceError(
                    "Gemini returned invalid JSON. Check backend logs for the raw model output.",
                    status_code=500,
                )

        if not isinstance(parsed, dict):
            raise AIReviewServiceError(
                "Gemini returned JSON in an unexpected shape. Expected a top-level JSON object.",
                status_code=500,
            )

        self._validate_required_fields(parsed)
        return parsed

    @staticmethod
    def _sanitize_json_response(raw_content: str) -> str:
        cleaned_response = raw_content.strip()
        cleaned_response = CODE_FENCE_PATTERN.sub("", cleaned_response).strip()

        if cleaned_response.lower().startswith("json\n"):
            cleaned_response = cleaned_response[5:].strip()

        return cleaned_response

    @staticmethod
    def _extract_json_object(cleaned_response: str) -> str | None:
        start = cleaned_response.find("{")
        end = cleaned_response.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None
        return cleaned_response[start : end + 1].strip()

    def _validate_required_fields(self, payload: dict[str, Any]) -> None:
        required_top_level = (
            "scores",
            "overall_score",
            "verdict",
            "confidence",
            "strengths",
            "red_flags",
            "improvements",
        )
        missing_top_level = [key for key in required_top_level if key not in payload]
        if missing_top_level:
            raise AIReviewServiceError(
                "Gemini returned incomplete JSON. Missing top-level fields: "
                + ", ".join(missing_top_level),
                status_code=500,
            )

        scores = payload.get("scores")
        if not isinstance(scores, dict):
            raise AIReviewServiceError(
                'Gemini returned invalid JSON. The "scores" field must be an object.',
                status_code=500,
            )

        missing_scores = [key for key in SCORE_KEYS if key not in scores]
        if missing_scores:
            raise AIReviewServiceError(
                "Gemini returned incomplete JSON. Missing score fields: " + ", ".join(missing_scores),
                status_code=500,
            )

    def _build_terminal_error(
        self,
        error: Exception | None,
        max_attempts: int,
        candidate_models: list[str],
    ) -> AIReviewServiceError:
        if isinstance(error, AIReviewServiceError):
            detail = error.detail
            if "invalid JSON" in detail or "incomplete JSON" in detail:
                detail = (
                    f"Gemini returned invalid JSON after {max_attempts} attempt(s). "
                    "Check backend logs for the raw model output."
                )
            return AIReviewServiceError(detail, status_code=error.status_code)

        if isinstance(error, asyncio.TimeoutError):
            return AIReviewServiceError(
                f"Gemini request timed out after {max_attempts} attempt(s).",
                status_code=500,
            )

        if isinstance(error, genai_errors.ClientError):
            code = getattr(error, "code", None)
            message = self._extract_error_message(error)

            if code in {401, 403}:
                detail = "Gemini authentication failed. Check GEMINI_API_KEY in .env and restart the backend."
            elif code == 404:
                detail = (
                    f"The configured Gemini model was not found. Tried models: {', '.join(candidate_models)}. "
                    "Check GEMINI_MODEL and the API version configuration."
                )
            elif code == 429:
                detail = "Gemini rate limit or quota was exceeded. Please retry in a moment."
            elif code == 400:
                detail = f"Gemini rejected the request: {message}"
            else:
                detail = f"Gemini client error: {message}"
            return AIReviewServiceError(detail, status_code=500)

        if isinstance(error, genai_errors.ServerError):
            return AIReviewServiceError(
                "Gemini is temporarily unavailable. Please retry shortly.",
                status_code=500,
            )

        if isinstance(error, genai_errors.APIError):
            return AIReviewServiceError(
                f"Gemini API call failed: {self._extract_error_message(error)}",
                status_code=500,
            )

        return AIReviewServiceError(
            f"Gemini evaluation failed after {max_attempts} attempt(s). "
            "Check backend logs for the raw response and stack trace.",
            status_code=500,
        )

    def _should_try_fallback_model(
        self,
        error: Exception,
        index: int,
        candidate_models: list[str],
    ) -> bool:
        if index >= len(candidate_models) - 1:
            return False

        if isinstance(error, genai_errors.ServerError):
            return True

        if isinstance(error, genai_errors.ClientError):
            code = getattr(error, "code", None)
            message = self._extract_error_message(error).lower()
            return code in {400, 404, 429} or "not found" in message or "unsupported" in message

        return False

    def _candidate_models(self) -> list[str]:
        models = [self.settings.gemini_model.strip(), FALLBACK_MODEL]
        ordered_models: list[str] = []
        for model_name in models:
            if model_name and model_name not in ordered_models:
                ordered_models.append(model_name)
        return ordered_models

    @staticmethod
    def _mask_secret(secret: str | None) -> str:
        if not secret:
            return "<missing>"
        if len(secret) <= 8:
            return "*" * len(secret)
        return f"{secret[:4]}...{secret[-4:]}"

    @staticmethod
    def _extract_error_message(error: Exception) -> str:
        message = getattr(error, "message", None)
        if isinstance(message, str) and message.strip():
            return message.strip()
        return str(error)

    @staticmethod
    def _safe_response_dump(response: Any) -> str:
        for attr in ("model_dump_json", "model_dump", "to_json_dict", "dict", "json"):
            value = getattr(response, attr, None)
            if callable(value):
                try:
                    dumped = value()
                    if isinstance(dumped, str):
                        return dumped
                    return json.dumps(dumped, default=str)
                except Exception:
                    continue
        return repr(response)
