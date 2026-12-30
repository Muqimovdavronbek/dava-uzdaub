export type SourceLanguage = "auto" | "zh" | "en" | "ru" | "ko";
export type TargetLanguage = "uz" | "en" | "ru" | "ko" | "zh";
export type TaskType = "dubbing" | "subtitle_only";
export type SubtitleLangMode = "uzbek" | "translated" | "bilingual" | "source_only";
export type SubtitlePosition = "bottom" | "top";
export type DubMode = "single_narrator" | "multi_speaker";
export type EngineMode = "free" | "pro";
export type SubtitleStyle = "cinema_gold" | "anime_clean" | "netflix_white";
export type SubtitleBurnMode = "soft" | "hard" | "both" | "files_only";
export type OutputFormat = "mkv" | "mp4";

export interface VoicePreset {
  id: string;
  name: string;
  gender: "male" | "female";
  description: string;
  edge_voice: string;
}

export interface SubtitleStyleOption {
  id: SubtitleStyle;
  name: string;
  description: string;
}

export interface SpeakerProfile {
  id?: number;
  job_id?: string;
  speaker_id: string;
  label: string;
  gender: string;
  avg_pitch_hz: number;
  voice_preset: string;
  custom_voice_id?: string;
  line_count: number;
}

export interface SegmentItem {
  id: number;
  job_id: string;
  chunk_index: number;
  idx: number;
  start_sec: number;
  end_sec: number;
  speaker_id: string;
  source_text: string;
  uzbek_text: string;
  emotion: string;
  audio_path: string;
  status: string;
}

export interface GlossaryEntry {
  source_term: string;
  uzbek_term: string;
  note?: string;
}

export interface ChunkRecord {
  chunk_index: number;
  start_sec: number;
  end_sec: number;
  status: string;
}

export interface JobRecord {
  id: string;
  title: string;
  source_path: string;
  source_language: SourceLanguage;
  detected_language: string;
  task_type?: TaskType;
  subtitle_lang_mode?: SubtitleLangMode;
  subtitle_target_language?: TargetLanguage;
  subtitle_font_size?: number;
  subtitle_position?: SubtitlePosition;
  dub_mode: DubMode;
  engine_mode: EngineMode;
  narrator_preset: string;
  subtitle_style: SubtitleStyle;
  subtitle_mode: SubtitleBurnMode;
  output_format: OutputFormat;
  ducking_level: number;
  use_embedded_subtitles: number;
  whisper_model: string;
  chunk_duration_sec: number;
  duration_sec: number;
  width: number;
  height: number;
  status: string;
  stage_message: string;
  progress: number;
  total_chunks: number;
  completed_chunks: number;
  output_video_path: string;
  output_srt_path: string;
  output_ass_path: string;
  output_audio_path: string;
  error_message: string;
  created_at: number;
  updated_at: number;
  is_running?: boolean;
  speakers?: SpeakerProfile[];
  chunks?: ChunkRecord[];
  glossary?: GlossaryEntry[];
  segment_count?: number;
}

export interface StudioSettingsData {
  engine_mode: EngineMode;
  whisper_model: string;
  chunk_duration_sec: number;
  ducking_level: number;
  default_dub_mode: DubMode;
  default_narrator_preset: string;
  default_subtitle_style: SubtitleStyle;
  default_subtitle_mode: SubtitleBurnMode;
  default_output_format: OutputFormat;
  use_embedded_subtitles: boolean;
  has_gemini_key: boolean;
  has_elevenlabs_key: boolean;
  gemini_api_key_masked: string;
  elevenlabs_api_key_masked: string;
}

export interface LocalBrowseResponse {
  current_dir: string;
  parent_dir: string;
  directories: { name: string; path: string }[];
  videos: { name: string; path: string; size_mb: number }[];
}
