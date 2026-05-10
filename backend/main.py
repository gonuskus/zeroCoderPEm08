"""FastAPI app for the competitor monitoring assistant."""
from __future__ import annotations

import base64
import logging
import time

import uvicorn
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import settings
from backend.models.schemas import (
    CompetitorAnalysis,
    HistoryResponse,
    ImageAnalysisResponse,
    ParseDemoRequest,
    ParseDemoResponse,
    ParsedContent,
    TextAnalysisRequest,
    TextAnalysisResponse,
)
from backend.services.history_service import history_service
from backend.services.openai_service import openai_service
from backend.services.parser_service import parser_service

logger = logging.getLogger("competitor_monitor.api")

app = FastAPI(
    title="Мониторинг конкурентов",
    description="MVP ассистент для анализа конкурентов с поддержкой текста и изображений",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    started_at = time.time()
    logger.info("HTTP %s %s started", request.method, request.url.path)
    response = await call_next(request)
    logger.info(
        "HTTP %s %s -> %s in %.3fs",
        request.method,
        request.url.path,
        response.status_code,
        time.time() - started_at,
    )
    return response


@app.on_event("startup")
async def startup_event() -> None:
    logger.info("=" * 72)
    logger.info("Server started: http://localhost:%s", settings.api_port)
    logger.info("ProxyAPI base URL: %s", settings.proxy_api_base_url)
    logger.info("Text model: %s", settings.openai_model)
    logger.info("Vision model: %s", settings.openai_vision_model)
    logger.info("PROXY_API_KEY configured: %s", bool(settings.proxy_api_key))
    logger.info("=" * 72)


@app.on_event("shutdown")
async def shutdown_event() -> None:
    logger.info("Server shutdown started")
    await parser_service.close()
    logger.info("Server shutdown complete")


@app.get("/")
async def root():
    return FileResponse("frontend/index.html")


@app.post("/analyzetext", response_model=TextAnalysisResponse)
@app.post("/analyze_text", response_model=TextAnalysisResponse)
async def analyze_text(request: TextAnalysisRequest):
    logger.info("Analyze text endpoint: chars=%s", len(request.text))
    try:
        analysis = await openai_service.analyze_text(request.text)
        history_service.add_entry(
            request_type="text",
            request_summary=request.text,
            response_summary=analysis.summary,
        )
        return TextAnalysisResponse(success=True, analysis=analysis)
    except Exception as exc:
        logger.exception("Text analysis failed")
        return TextAnalysisResponse(success=False, error=str(exc))


@app.post("/analyzeimage", response_model=ImageAnalysisResponse)
@app.post("/analyze_image", response_model=ImageAnalysisResponse)
async def analyze_image(file: UploadFile = File(...)):
    allowed_types = {"image/jpeg", "image/png", "image/gif", "image/webp"}
    logger.info("Analyze image endpoint: filename=%s type=%s", file.filename, file.content_type)
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Неподдерживаемый тип файла. Разрешены: {', '.join(sorted(allowed_types))}",
        )

    try:
        content = await file.read()
        logger.info("Image uploaded: %.1f KB", len(content) / 1024)
        image_base64 = base64.b64encode(content).decode("utf-8")
        analysis = await openai_service.analyze_image(image_base64, file.content_type or "image/jpeg")
        history_service.add_entry(
            request_type="image",
            request_summary=f"Изображение: {file.filename}",
            response_summary=analysis.description or "Анализ изображения",
        )
        return ImageAnalysisResponse(success=True, analysis=analysis)
    except Exception as exc:
        logger.exception("Image analysis failed")
        return ImageAnalysisResponse(success=False, error=str(exc))


async def _analyze_parsed_site(
    url: str,
    title: str | None,
    h1: str | None,
    first_paragraph: str | None,
    screenshot_bytes: bytes | None,
    error: str | None,
) -> ParsedContent:
    if error:
        if not any((title, h1, first_paragraph, screenshot_bytes)):
            logger.error("Parser returned error for %s: %s", url, error)
            return ParsedContent(url=url, error=error)
        logger.warning("Parser returned warning with partial content for %s: %s", url, error)

    if screenshot_bytes:
        screenshot_base64 = parser_service.screenshot_to_base64(screenshot_bytes)
        try:
            analysis = await openai_service.analyze_website_screenshot(
                screenshot_base64=screenshot_base64,
                url=url,
                title=title,
                h1=h1,
                first_paragraph=first_paragraph,
            )
        except Exception:
            logger.exception("Website screenshot analysis failed; falling back to parsed text")
            try:
                analysis = await openai_service.analyze_parsed_content(title, h1, first_paragraph)
                analysis.summary = (
                    "Скриншот страницы получен, но AI-сервис разорвал соединение при анализе изображения. "
                    "Показан анализ по извлеченному тексту страницы. "
                    f"{analysis.summary}"
                ).strip()
            except Exception:
                logger.exception("Parsed text fallback analysis failed")
                analysis = CompetitorAnalysis(
                    summary=(
                        "Страница открылась в Chrome, но AI-сервис разорвал соединение при анализе. "
                        "Повторите запрос позже или попробуйте текстовый анализ с фрагментом страницы."
                    )
                )
    else:
        logger.warning("No screenshot for %s, falling back to text analysis", url)
        analysis = await openai_service.analyze_parsed_content(title, h1, first_paragraph)
    if error and analysis.summary:
        analysis.summary = f"{error} {analysis.summary}"

    history_service.add_entry(
        request_type="parse",
        request_summary=f"URL: {url}",
        response_summary=analysis.summary or title or "Анализ сайта",
    )
    return ParsedContent(
        url=url,
        title=title,
        h1=h1,
        first_paragraph=first_paragraph,
        analysis=analysis,
        error=error,
    )


@app.get("/parsedemo", response_model=ParseDemoResponse)
@app.post("/parsedemo", response_model=ParseDemoResponse)
@app.post("/parse_demo", response_model=ParseDemoResponse)
async def parse_demo(request: ParseDemoRequest | None = None):
    request_url = request.url if request else None
    logger.info("Parse demo endpoint: url=%s", request_url or "configured competitors")
    try:
        if request_url:
            title, h1, first_paragraph, screenshot_bytes, error = await parser_service.parse_url(request_url)
            data = await _analyze_parsed_site(request_url, title, h1, first_paragraph, screenshot_bytes, error)
            if data.error and not data.analysis:
                return ParseDemoResponse(success=False, error=data.error)
            return ParseDemoResponse(success=True, data=data, items=[data])

        parsed_sites = await parser_service.parse_competitor_sites()
        items = [
            await _analyze_parsed_site(url, title, h1, first_paragraph, screenshot_bytes, error)
            for url, title, h1, first_paragraph, screenshot_bytes, error in parsed_sites
        ]
        successful_items = [item for item in items if item.analysis]
        if not successful_items:
            error = items[0].error if items else "В config.py не указаны URL конкурентов"
            return ParseDemoResponse(success=False, error=error)
        return ParseDemoResponse(success=True, data=successful_items[0], items=items)
    except Exception as exc:
        logger.exception("Website parse failed")
        return ParseDemoResponse(success=False, error=str(exc))


@app.get("/history", response_model=HistoryResponse)
async def get_history():
    items = history_service.get_history()
    return HistoryResponse(items=items, total=len(items))


@app.delete("/history")
async def clear_history():
    history_service.clear_history()
    return {"success": True, "message": "История очищена"}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "Competitor Monitor", "version": "1.0.0"}


app.mount("/static", StaticFiles(directory="frontend"), name="static")


if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )
