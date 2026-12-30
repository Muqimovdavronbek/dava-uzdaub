from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field

SourceLanguage = Literal["auto", "zh", "en", "ru", "ko"]
TargetLanguage = Literal["uz", "en", "ru", "ko", "zh"]
TaskType = Literal["dubbing", "subtitle_only"]
SubtitleLangMode = Literal["uzbek", "translated", "bilingual", "source_only"]
SubtitlePosition = Literal["bottom", "top"]
DubMode = Literal["single_narrator", "multi_speaker"]
EngineMode = Literal["free", "pro"]
SubtitleBurnMode = Literal["soft", "hard", "both", "files_only"]
OutputFormat = Literal["mkv", "mp4"]
SubtitleStyle = Literal["cinema_gold", "anime_clean", "netflix_white"]

JobStatus = Literal[
    "queued",
    "probing",
    "extracting",
    "transcribing",
    "translating",
    "synthesizing",
    "mixing",
    "muxing",
    "paused",
    "completed",
    "failed",
]


class CreateJobRequest(BaseModel):
    title: Optional[str] = None
    source_path: str = Field(..., description="Absolute path to local video file or uploaded file")
    source_language: SourceLanguage = "auto"
    dub_mode: DubMode = "multi_speaker"
    engine_mode: EngineMode = "free"
    narrator_preset: str = "cinema_baritone"
    subtitle_style: SubtitleStyle = "cinema_gold"
    subtitle_mode: SubtitleBurnMode = "soft"
    output_format: OutputFormat = "mkv"
    ducking_level: float = Field(default=0.22, ge=0.0, le=0.8)
    use_embedded_subtitles: bool = True
    whisper_model: str = "base"
    chunk_duration_sec: int = Field(default=600, ge=60, le=900)
    glossary: list[dict[str, str]] = Field(default_factory=list)


class SegmentUpdate(BaseModel):
    uzbek_text: Optional[str] = None
    speaker_id: Optional[str] = None
    emotion: Optional[str] = None
    start: Optional[float] = None
    end: Optional[float] = None


class SpeakerUpdate(BaseModel):
    label: Optional[str] = None
    voice_preset: Optional[str] = None
    gender: Optional[str] = None


class GlossaryItem(BaseModel):
    source_term: str
    uzbek_term: str
    note: str = ""


class CreateSubtitleJobRequest(BaseModel):
    title: Optional[str] = None
    source_path: str = Field(..., description="Absolute path to local video file or uploaded file")
    source_language: SourceLanguage = "auto"
    subtitle_target_language: TargetLanguage = "uz"
    subtitle_lang_mode: SubtitleLangMode = "translated"
    subtitle_style: SubtitleStyle = "cinema_gold"
    subtitle_font_size: int = Field(default=52, ge=32, le=80)
    subtitle_position: SubtitlePosition = "bottom"
    subtitle_mode: SubtitleBurnMode = "files_only"
    output_format: OutputFormat = "mkv"
    engine_mode: EngineMode = "free"
    whisper_model: str = "base"
    chunk_duration_sec: int = Field(default=600, ge=60, le=900)
    glossary: list[dict[str, str]] = Field(default_factory=list)


class SubtitleSettingsUpdate(BaseModel):
    subtitle_style: Optional[SubtitleStyle] = None
    subtitle_font_size: Optional[int] = Field(default=None, ge=32, le=80)
    subtitle_position: Optional[SubtitlePosition] = None
    subtitle_lang_mode: Optional[SubtitleLangMode] = None
    subtitle_mode: Optional[SubtitleBurnMode] = None
    output_format: Optional[OutputFormat] = None


class UpgradeToDubbingRequest(BaseModel):
    dub_mode: DubMode = "multi_speaker"
    narrator_preset: str = "cinema_baritone"
    ducking_level: float = Field(default=0.22, ge=0.0, le=0.8)
    subtitle_mode: Literal["soft", "hard", "both"] = "soft"
    output_format: OutputFormat = "mkv"


class VoicePreviewRequest(BaseModel):
    preset_id: str
    text: str = "Salom! Men UzDub Studio kino va anime dublyaj ovoziman. Bugun ajoyib sarguzasht boshlanadi!"
    engine_mode: EngineMode = "free"
