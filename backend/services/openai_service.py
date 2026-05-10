"""ProxyAPI client service using the OpenAI-compatible SDK."""
from __future__ import annotations

import json
import logging
import re
import time

from openai import OpenAI

from backend.config import settings
from backend.models.schemas import CompetitorAnalysis, ImageAnalysis
from backend.prompts.openai_prompts import (
    IMAGE_ANALYSIS_SYSTEM_PROMPT,
    TEXT_ANALYSIS_SYSTEM_PROMPT,
    WEBSITE_SCREENSHOT_ANALYSIS_SYSTEM_PROMPT,
)

logger = logging.getLogger("competitor_monitor.ai")


class OpenAIService:
    """Analyze text and images through ProxyAPI."""

    def __init__(self) -> None:
        logger.info(
            "AI service init: base_url=%s text_model=%s vision_model=%s timeout=%ss retries=%s",
            settings.proxy_api_base_url,
            settings.openai_model,
            settings.openai_vision_model,
            settings.openai_timeout,
            settings.openai_max_retries,
        )
        if not settings.proxy_api_key:
            logger.warning("PROXY_API_KEY is not configured")
        self.client = OpenAI(
            api_key=settings.proxy_api_key,
            base_url=settings.proxy_api_base_url,
            timeout=settings.openai_timeout,
            max_retries=settings.openai_max_retries,
        )
        self.model = settings.openai_model
        self.vision_model = settings.openai_vision_model

    def _parse_json_response(self, content: str) -> dict:
        logger.info("Parsing model JSON response: %s chars", len(content or ""))
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", content or "")
        if json_match:
            content = json_match.group(1)

        json_match = re.search(r"\{[\s\S]*\}", content or "")
        if json_match:
            content = json_match.group(0)

        try:
            return json.loads(content or "{}")
        except json.JSONDecodeError:
            logger.exception("Model returned invalid JSON")
            logger.debug("Raw model response: %s", content)
            return {}

    async def analyze_text(self, text: str) -> CompetitorAnalysis:
        logger.info("Starting text analysis: chars=%s", len(text))
        started_at = time.time()

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": TEXT_ANALYSIS_SYSTEM_PROMPT},
                {"role": "user", "content": f"Проанализируй текст конкурента:\n\n{text}"},
            ],
            max_completion_tokens=2000,
        )
        logger.info("Text analysis response received in %.2fs", time.time() - started_at)
        data = self._parse_json_response(response.choices[0].message.content or "")
        return CompetitorAnalysis(
            strengths=data.get("strengths", []),
            weaknesses=data.get("weaknesses", []),
            unique_offers=data.get("unique_offers", []),
            recommendations=data.get("recommendations", []),
            design_score=data.get("design_score", 0),
            animation_potential=data.get("animation_potential", ""),
            summary=data.get("summary", ""),
        )

    async def analyze_image(self, image_base64: str, mime_type: str = "image/jpeg") -> ImageAnalysis:
        logger.info("Starting image analysis: base64_chars=%s mime=%s", len(image_base64), mime_type)
        started_at = time.time()

        response = self.client.chat.completions.create(
            model=self.vision_model,
            messages=[
                {"role": "system", "content": IMAGE_ANALYSIS_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Проанализируй изображение с точки зрения маркетинга, UX/UI и дизайна."},
                        {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{image_base64}"}},
                    ],
                },
            ],
            max_completion_tokens=2000,
        )
        logger.info("Image analysis response received in %.2fs", time.time() - started_at)
        data = self._parse_json_response(response.choices[0].message.content or "")
        return ImageAnalysis(
            description=data.get("description", ""),
            marketing_insights=data.get("marketing_insights", []),
            visual_style_score=data.get("visual_style_score", 5),
            design_score=data.get("design_score", data.get("visual_style_score", 5)),
            visual_style_analysis=data.get("visual_style_analysis", ""),
            animation_potential=data.get("animation_potential", ""),
            recommendations=data.get("recommendations", []),
        )

    async def analyze_parsed_content(
        self,
        title: str | None,
        h1: str | None,
        paragraph: str | None,
    ) -> CompetitorAnalysis:
        parts = []
        if title:
            parts.append(f"Title: {title}")
        if h1:
            parts.append(f"H1: {h1}")
        if paragraph:
            parts.append(f"Первый абзац: {paragraph}")

        combined_text = "\n\n".join(parts)
        if not combined_text.strip():
            return CompetitorAnalysis(summary="Не удалось извлечь контент для анализа.")
        return await self.analyze_text(combined_text)

    async def analyze_website_screenshot(
        self,
        screenshot_base64: str,
        url: str,
        title: str | None = None,
        h1: str | None = None,
        first_paragraph: str | None = None,
    ) -> CompetitorAnalysis:
        logger.info("Starting website screenshot analysis: url=%s screenshot_chars=%s", url, len(screenshot_base64))
        started_at = time.time()
        context = "\n".join(
            part
            for part in (
                f"URL: {url}",
                f"Title: {title}" if title else "",
                f"H1: {h1}" if h1 else "",
                f"Первый абзац: {first_paragraph[:300]}" if first_paragraph else "",
            )
            if part
        )

        response = self.client.chat.completions.create(
            model=self.vision_model,
            messages=[
                {"role": "system", "content": WEBSITE_SCREENSHOT_ANALYSIS_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"Проведи комплексный анализ сайта конкурента:\n\n{context}"},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{screenshot_base64}"}},
                    ],
                },
            ],
            max_completion_tokens=3000,
        )
        logger.info("Website screenshot response received in %.2fs", time.time() - started_at)
        data = self._parse_json_response(response.choices[0].message.content or "")
        return CompetitorAnalysis(
            strengths=data.get("strengths", []),
            weaknesses=data.get("weaknesses", []),
            unique_offers=data.get("unique_offers", []),
            recommendations=data.get("recommendations", []),
            design_score=data.get("design_score", 0),
            animation_potential=data.get("animation_potential", ""),
            summary=data.get("summary", ""),
        )


openai_service = OpenAIService()
