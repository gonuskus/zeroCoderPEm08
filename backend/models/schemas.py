"""API request and response schemas."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class TextAnalysisRequest(BaseModel):
    text: str = Field(..., min_length=10, description="Competitor text to analyze")


class ParseDemoRequest(BaseModel):
    url: str | None = Field(
        default=None,
        min_length=3,
        description="Website URL to open in Chrome. If empty, configured competitor URLs are used.",
    )


class CompetitorAnalysis(BaseModel):
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    unique_offers: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    design_score: int = Field(0, ge=0, le=10)
    animation_potential: str = ""
    summary: str = ""


class ImageAnalysis(BaseModel):
    description: str = ""
    marketing_insights: list[str] = Field(default_factory=list)
    visual_style_score: int = Field(0, ge=0, le=10)
    design_score: int = Field(0, ge=0, le=10)
    visual_style_analysis: str = ""
    animation_potential: str = ""
    recommendations: list[str] = Field(default_factory=list)


class ParsedContent(BaseModel):
    url: str
    title: str | None = None
    h1: str | None = None
    first_paragraph: str | None = None
    analysis: CompetitorAnalysis | None = None
    error: str | None = None


class TextAnalysisResponse(BaseModel):
    success: bool
    analysis: CompetitorAnalysis | None = None
    error: str | None = None


class ImageAnalysisResponse(BaseModel):
    success: bool
    analysis: ImageAnalysis | None = None
    error: str | None = None


class ParseDemoResponse(BaseModel):
    success: bool
    data: ParsedContent | None = None
    items: list[ParsedContent] = Field(default_factory=list)
    error: str | None = None


class HistoryItem(BaseModel):
    id: str
    timestamp: datetime
    request_type: str
    request_summary: str
    response_summary: str


class HistoryResponse(BaseModel):
    items: list[HistoryItem]
    total: int
