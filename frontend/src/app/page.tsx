"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Clock,
  Film,
  HardDrive,
  Languages,
  Loader2,
  Mic,
  PauseCircle,
  Play,
  Plus,
  Sparkles,
  Subtitles,
  Trash2,
  Upload,
  Users,
  Volume2,
  XCircle,
} from "lucide-react";
import { api, DEFAULT_SUBTITLE_STYLES, DEFAULT_VOICES, formatTimecode } from "@/lib/api";
import type {
  DubMode,
  GlossaryEntry,
  JobRecord,
  OutputFormat,
  SourceLanguage,
  SubtitleBurnMode,
  SubtitleStyle,
  SubtitleStyleOption,
  VoicePreset,
} from "@/lib/types";
import { LocalFileModal } from "@/components/LocalFileModal";

const LANG_OPTIONS: { code: SourceLanguage; label: string; badge: string }[] = [
  { code: "auto", label: "Avto", badge: "AUTO" },
  { code: "zh", label: "Xitoy", badge: "ZH" },
  { code: "en", label: "Ingliz", badge: "EN" },
  { code: "ru", label: "Rus", badge: "RU" },
  { code: "ko", label: "Koreys", badge: "KO" },
];

const STATUS_BADGE: Record<string, { label: string; cls: string }> = {
  queued: { label: "Navbatda", cls: "bg-slate-700/60 text-slate-300" },
  probing: { label: "Tahlil", cls: "bg-sky-500/15 text-sky-300" },
  extracting: { label: "Audio", cls: "bg-sky-500/15 text-sky-300" },
  transcribing: { label: "Nutq→Matn", cls: "bg-indigo-500/15 text-indigo-300" },
  translating: { label: "Tarjima", cls: "bg-violet-500/15 text-violet-300" },
  synthesizing: { label: "Ovozlashtirish", cls: "bg-amber-500/15 text-amber-300" },
  mixing: { label: "Studiya Miks", cls: "bg-amber-500/15 text-amber-300" },
  muxing: { label: "16:9 Yig‘ish", cls: "bg-amber-500/15 text-amber-300" },
  paused: { label: "Pauzada", cls: "bg-orange-500/15 text-orange-300" },
  completed: { label: "Tayyor", cls: "bg-emerald-500/15 text-emerald-300" },
  failed: { label: "Xatolik", cls: "bg-rose-500/15 text-rose-300" },
};

export default function StudioDashboard() {
  const [jobs, setJobs] = useState<JobRecord[]>([]);
  const [voices, setVoices] = useState<VoicePreset[]>(DEFAULT_VOICES);
  const [subStyles, setSubStyles] = useState<SubtitleStyleOption[]>(DEFAULT_SUBTITLE_STYLES);
  const [proReady, setProReady] = useState(false);
  const [backendConnected, setBackendConnected] = useState<boolean | null>(null);

  // Form states
  const [sourcePath, setSourcePath] = useState("");
  const [title, setTitle] = useState("");
  const [sourceLanguage, setSourceLanguage] = useState<SourceLanguage>("auto");
  const [dubMode, setDubMode] = useState<DubMode>("multi_speaker");
  const [narratorPreset, setNarratorPreset] = useState("cinema_baritone");
  const [subtitleStyle, setSubtitleStyle] = useState<SubtitleStyle>("cinema_gold");
  const [subtitleMode, setSubtitleMode] = useState<SubtitleBurnMode>("soft");
  const [outputFormat, setOutputFormat] = useState<OutputFormat>("mkv");
  const [duckingLevel, setDuckingLevel] = useState(0.22);
  const [whisperModel, setWhisperModel] = useState("base");
  const [useEmbeddedSubtitles, setUseEmbeddedSubtitles] = useState(true);
  const [glossary, setGlossary] = useState<GlossaryEntry[]>([]);
  const [showGlossary, setShowGlossary] = useState(false);

  // UI states
  const [browseOpen, setBrowseOpen] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [previewingVoice, setPreviewingVoice] = useState<string | null>(null);
  const [error, setError] = useState("");
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const loadAll = async () => {
    try {
      const [h, p, j, s] = await Promise.all([
        api.health(),
        api.presets(),
        api.listJobs(),
        api.getSettings(),
      ]);
      setProReady(h.pro_gemini_ready);
      if (p.voices.length > 0) setVoices(p.voices);
      if (p.subtitle_styles.length > 0) setSubStyles(p.subtitle_styles);
      setJobs(j);
      setWhisperModel(s.whisper_model || "base");
      setBackendConnected(true);
    } catch {
      setBackendConnected(false);
    }
  };

  useEffect(() => {
    loadAll();
    const timer = setInterval(() => {
      api.listJobs().then(setJobs).catch(() => {});
    }, 3500);
    return () => clearInterval(timer);
  }, []);

  const handleFileUpload = async (file: File) => {
    setUploading(true);
    setError("");
    try {
      const res = await api.uploadVideo(file);
      setSourcePath(res.source_path);
      if (!title) {
        setTitle(file.name.replace(/\.[^.]+$/, ""));
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Faylni yuklab bo‘lmadi");
    } finally {
      setUploading(false);
    }
  };

  const handlePreviewVoice = async (presetId: string) => {
    setPreviewingVoice(presetId);
    try {
      const url = await api.previewVoice(presetId);
      if (audioRef.current) {
        audioRef.current.pause();
      }
      const audio = new Audio(url);
      audioRef.current = audio;
      await audio.play();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Ovozni tinglab bo‘lmadi");
    } finally {
      setPreviewingVoice(null);
    }
  };

  const handleCreateJob = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!sourcePath.trim()) {
      setError("Avval video faylini yuklang yoki kompyuterdan tanlang.");
      return;
    }
    setSubmitting(true);
    setError("");
    try {
      await api.createJob({
        title: title.trim() || undefined,
        source_path: sourcePath.trim(),
        source_language: sourceLanguage,
        dub_mode: dubMode,
        engine_mode: proReady ? "pro" : "free",
        narrator_preset: narratorPreset,
        subtitle_style: subtitleStyle,
        subtitle_mode: subtitleMode,
        output_format: outputFormat,
        ducking_level: duckingLevel,
        use_embedded_subtitles: useEmbeddedSubtitles,
        whisper_model: whisperModel,
        glossary: glossary.filter((g) => g.source_term.trim() && g.uzbek_term.trim()),
      });
      setSourcePath("");
      setTitle("");
      const updated = await api.listJobs();
      setJobs(updated);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Loyihani boshlab bo‘lmadi");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id: string) => {
    await api.deleteJob(id);
    setJobs((prev) => prev.filter((j) => j.id !== id));
  };

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      {/* LEFT: New Dubbing Project Creator */}
      <section className="lg:col-span-7">
        <form
          onSubmit={handleCreateJob}
          className="rounded-2xl border border-slate-800/90 bg-[#0f131f]/90 p-5 shadow-2xl sm:p-6"
        >
          <div className="mb-5 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h1 className="text-xl font-bold text-white">
                Yangi Film / Anime Dublyaj Qilish
              </h1>
              <p className="mt-0.5 text-xs text-slate-400">
                API kalitsiz tayyor ishlaydi · 1–2 soatlik filmlarni bo‘laklab qotmasdan tarjima qiladi
              </p>
            </div>
            <span className="rounded-full border border-amber-400/30 bg-amber-400/10 px-3 py-1 text-xs font-medium text-amber-300">
              16:9 Kino Formati
            </span>
          </div>

          {backendConnected === false && (
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-400/35 bg-amber-400/10 px-4 py-3 text-xs text-amber-100">
              <span>
                Dava Uzdaub Backend serveri ulanmagan. Kompyuterda <code className="rounded bg-black/40 px-1.5 py-0.5 font-mono">./start.sh</code> ni ishga tushiring yoki Server URL kiriting.
              </span>
              <Link
                href="/settings"
                className="rounded-lg bg-amber-400 px-3 py-1.5 font-bold text-slate-950"
              >
                Server ulash
              </Link>
            </div>
          )}

          {error && (
            <div className="mb-4 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
              {error}
            </div>
          )}

          {/* Video File Picker */}
          <div className="mb-5 space-y-2.5">
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              1. Video Fayl (MP4, MKV, MOV, AVI)
            </label>
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
              <button
                type="button"
                onClick={() => setBrowseOpen(true)}
                className="flex items-center justify-center gap-2 rounded-xl border border-amber-400/40 bg-amber-400/10 px-4 py-3.5 text-sm font-semibold text-amber-200 transition hover:bg-amber-400/20"
              >
                <HardDrive className="h-4 w-4" />
                <span>Kompyuterdan tanlash (1–2 soatlik)</span>
              </button>

              <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-slate-700 bg-slate-900/80 px-4 py-3.5 text-sm font-medium text-slate-200 transition hover:border-slate-600 hover:bg-slate-800">
                {uploading ? (
                  <Loader2 className="h-4 w-4 animate-spin text-amber-400" />
                ) : (
                  <Upload className="h-4 w-4 text-violet-400" />
                )}
                <span>{uploading ? "Yuklanmoqda..." : "Brauzerdan yuklash"}</span>
                <input
                  type="file"
                  accept="video/*,.mkv"
                  className="hidden"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) handleFileUpload(f);
                  }}
                />
              </label>
            </div>

            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
              <input
                value={sourcePath}
                onChange={(e) => setSourcePath(e.target.value)}
                placeholder="Video fayl yo‘li (/home/admin3011/Videos/anime.mkv)"
                className="rounded-xl border border-slate-800 bg-slate-950 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 outline-none focus:border-amber-400"
              />
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Loyiha nomi (masalan: Demon Slayer 1-qism)"
                className="rounded-xl border border-slate-800 bg-slate-950 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 outline-none focus:border-amber-400"
              />
            </div>
          </div>

          {/* Source Language */}
          <div className="mb-5 space-y-2">
            <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
              <Languages className="h-3.5 w-3.5 text-amber-400" />
              2. Asl Til → O‘zbek Tili
            </label>
            <div className="grid grid-cols-5 gap-2">
              {LANG_OPTIONS.map((lang) => (
                <button
                  key={lang.code}
                  type="button"
                  onClick={() => setSourceLanguage(lang.code)}
                  className={`flex flex-col items-center rounded-xl border px-2 py-2.5 text-xs font-semibold transition ${
                    sourceLanguage === lang.code
                      ? "border-amber-400 bg-amber-400/15 text-amber-200 shadow-sm shadow-amber-500/20"
                      : "border-slate-800 bg-slate-950/70 text-slate-400 hover:border-slate-700 hover:text-slate-200"
                  }`}
                >
                  <span className="text-[10px] tracking-wider opacity-70">{lang.badge}</span>
                  <span className="mt-0.5 text-sm">{lang.label}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Dubbing Voice Mode */}
          <div className="mb-5 space-y-2.5">
            <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
              <Mic className="h-3.5 w-3.5 text-violet-400" />
              3. Dublyaj Ovoz Uslubi
            </label>
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
              <button
                type="button"
                onClick={() => setDubMode("multi_speaker")}
                className={`rounded-xl border p-3.5 text-left transition ${
                  dubMode === "multi_speaker"
                    ? "border-violet-400 bg-violet-500/15"
                    : "border-slate-800 bg-slate-950/70 hover:border-slate-700"
                }`}
              >
                <div className="flex items-center gap-2 font-semibold text-white">
                  <Users className="h-4 w-4 text-violet-400" />
                  <span>Ko‘p Ovozli Dublyaj</span>
                </div>
                <p className="mt-1 text-xs text-slate-400">
                  Erkak, ayol va anime qahramonlarini avtomatik ajratib, 6 xil studiya ovoziga taqsimlaydi
                </p>
              </button>

              <button
                type="button"
                onClick={() => setDubMode("single_narrator")}
                className={`rounded-xl border p-3.5 text-left transition ${
                  dubMode === "single_narrator"
                    ? "border-amber-400 bg-amber-400/15"
                    : "border-slate-800 bg-slate-950/70 hover:border-slate-700"
                }`}
              >
                <div className="flex items-center gap-2 font-semibold text-white">
                  <Mic className="h-4 w-4 text-amber-400" />
                  <span>1-Diktor (Kino Studiya)</span>
                </div>
                <p className="mt-1 text-xs text-slate-400">
                  Bitta chiroyli, o‘ziga xos professional diktor ovozi + original fon musiqasi
                </p>
              </button>
            </div>

            {/* Narrator / Default Voice Selector + Preview */}
            <div className="flex items-center gap-2">
              <select
                value={narratorPreset}
                onChange={(e) => setNarratorPreset(e.target.value)}
                className="flex-1 rounded-xl border border-slate-800 bg-slate-950 px-3.5 py-2.5 text-sm text-slate-100 outline-none focus:border-amber-400"
              >
                {voices.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.name} — {v.description}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={() => handlePreviewVoice(narratorPreset)}
                disabled={previewingVoice !== null}
                className="flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2.5 text-xs font-semibold text-amber-300 transition hover:bg-slate-800 disabled:opacity-50"
              >
                {previewingVoice === narratorPreset ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Volume2 className="h-4 w-4" />
                )}
                <span>Tinglash</span>
              </button>
            </div>
          </div>

          {/* 16:9 Cinema Format, Subtitles & Audio Ducking */}
          <div className="mb-5 grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1.5 flex items-center gap-1 text-xs font-medium text-slate-400">
                <Subtitles className="h-3.5 w-3.5 text-amber-400" />
                Subtitr Dizayni
              </label>
              <select
                value={subtitleStyle}
                onChange={(e) => setSubtitleStyle(e.target.value as SubtitleStyle)}
                className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-slate-100 outline-none focus:border-amber-400"
              >
                {subStyles.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-400">
                Subtitr Rejimi
              </label>
              <select
                value={subtitleMode}
                onChange={(e) => setSubtitleMode(e.target.value as SubtitleBurnMode)}
                className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-slate-100 outline-none focus:border-amber-400"
              >
                <option value="soft">Yumshoq (Yoqish/O‘chirish · Tezkor)</option>
                <option value="hard">Videoga chizilgan (Hardsub)</option>
                <option value="both">Ikkalasi (MKV)</option>
              </select>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-400">
                Eksport Formati
              </label>
              <select
                value={outputFormat}
                onChange={(e) => setOutputFormat(e.target.value as OutputFormat)}
                className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-slate-100 outline-none focus:border-amber-400"
              >
                <option value="mkv">MKV (Dual-Audio + ASS · Tavsiya)</option>
                <option value="mp4">MP4 (Hamma qurilmalar uchun)</option>
              </select>
            </div>
          </div>

          {/* Background Music Ducking & Speed Options */}
          <div className="mb-5 grid grid-cols-1 gap-3 rounded-xl border border-slate-800/80 bg-slate-950/60 p-3.5 sm:grid-cols-2">
            <div>
              <div className="mb-1 flex items-center justify-between text-xs">
                <span className="text-slate-300">Fon musiqasi / effektlar (BGM)</span>
                <span className="font-mono font-semibold text-amber-300">
                  {Math.round(duckingLevel * 100)}%
                </span>
              </div>
              <input
                type="range"
                min={0.05}
                max={0.55}
                step={0.05}
                value={duckingLevel}
                onChange={(e) => setDuckingLevel(parseFloat(e.target.value))}
                className="w-full accent-amber-400"
              />
            </div>

            <div className="flex flex-col justify-center gap-2">
              <label className="flex cursor-pointer items-center gap-2 text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={useEmbeddedSubtitles}
                  onChange={(e) => setUseEmbeddedSubtitles(e.target.checked)}
                  className="h-4 w-4 rounded border-slate-700 bg-slate-900 accent-amber-400"
                />
                <span>MKV ichida subtitr bo‘lsa 1 soniyada ishlatish</span>
              </label>
              <div className="flex items-center justify-between text-xs text-slate-400">
                <span>Whisper CPU modeli:</span>
                <select
                  value={whisperModel}
                  onChange={(e) => setWhisperModel(e.target.value)}
                  className="rounded-lg border border-slate-800 bg-slate-900 px-2 py-1 text-xs text-slate-200"
                >
                  <option value="tiny">tiny (eng tez)</option>
                  <option value="base">base (muvozanatli · tavsiya)</option>
                  <option value="small">small (aniqroq)</option>
                </select>
              </div>
            </div>
          </div>

          {/* Character Glossary (collapsible) */}
          <div className="mb-5">
            <button
              type="button"
              onClick={() => setShowGlossary((v) => !v)}
              className="flex items-center gap-2 text-xs font-semibold text-slate-300 hover:text-amber-300"
            >
              <BookOpen className="h-4 w-4 text-amber-400" />
              <span>
                Qahramonlar ismlari glossariysi ({glossary.length}) — 1–2 soatlik film/anime uchun
              </span>
            </button>
            {showGlossary && (
              <div className="mt-2.5 space-y-2 rounded-xl border border-slate-800 bg-slate-950/70 p-3">
                {glossary.map((item, idx) => (
                  <div key={idx} className="flex gap-2">
                    <input
                      value={item.source_term}
                      onChange={(e) =>
                        setGlossary((prev) =>
                          prev.map((g, i) => (i === idx ? { ...g, source_term: e.target.value } : g))
                        )
                      }
                      placeholder="Asl ism (masalan: Tanjiro)"
                      className="flex-1 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-xs text-white"
                    />
                    <input
                      value={item.uzbek_term}
                      onChange={(e) =>
                        setGlossary((prev) =>
                          prev.map((g, i) => (i === idx ? { ...g, uzbek_term: e.target.value } : g))
                        )
                      }
                      placeholder="O‘zbekcha (Tanjiro)"
                      className="flex-1 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-xs text-white"
                    />
                    <button
                      type="button"
                      onClick={() => setGlossary((prev) => prev.filter((_, i) => i !== idx))}
                      className="rounded-lg px-2 text-slate-400 hover:text-rose-400"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
                <button
                  type="button"
                  onClick={() =>
                    setGlossary((prev) => [...prev, { source_term: "", uzbek_term: "" }])
                  }
                  className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-300 hover:text-white"
                >
                  <Plus className="h-3.5 w-3.5" />
                  <span>Qahramon / atama qo‘shish</span>
                </button>
              </div>
            )}
          </div>

          <button
            type="submit"
            disabled={submitting || uploading}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-400 to-orange-500 px-5 py-3.5 text-sm font-bold text-slate-950 shadow-lg shadow-amber-500/20 transition hover:brightness-105 disabled:opacity-50"
          >
            {submitting ? (
              <Loader2 className="h-5 w-5 animate-spin" />
            ) : (
              <Sparkles className="h-5 w-5" />
            )}
            <span>O‘zbekcha Dublyajni Boshlash</span>
          </button>
        </form>
      </section>

      {/* RIGHT: Jobs List */}
      <section className="lg:col-span-5">
        <div className="rounded-2xl border border-slate-800/90 bg-[#0f131f]/90 p-5 shadow-2xl">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-base font-bold text-white">
              <Film className="h-4 w-4 text-amber-400" />
              Loyihalar ({jobs.length})
            </h2>
            <span className="text-xs text-slate-400">Checkpoint saqlanadi</span>
          </div>

          {jobs.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-800 py-14 text-center">
              <Film className="mx-auto h-9 w-9 text-slate-600" />
              <p className="mt-2 text-sm font-medium text-slate-300">
                Hali birorta video tarjima qilinmagan
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Chap tomondan film yoki anime tanlab dublyajni boshlang
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {jobs.map((job) => {
                const badge = STATUS_BADGE[job.status] || {
                  label: job.status,
                  cls: "bg-slate-700 text-slate-200",
                };
                return (
                  <div
                    key={job.id}
                    className="rounded-xl border border-slate-800/90 bg-slate-950/70 p-4 transition hover:border-slate-700"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <Link
                          href={`/job?id=${job.id}`}
                          className="block truncate text-sm font-bold text-white hover:text-amber-300"
                        >
                          {job.title}
                        </Link>
                        <div className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-slate-400">
                          <span className={`rounded-full px-2 py-0.5 font-semibold ${badge.cls}`}>
                            {badge.label}
                          </span>
                          <span
                            className={`rounded-full px-2 py-0.5 font-semibold ${
                              job.task_type === "subtitle_only"
                                ? "bg-sky-500/15 text-sky-300"
                                : "bg-amber-500/15 text-amber-300"
                            }`}
                          >
                            {job.task_type === "subtitle_only" ? "Subtitr" : "Dublyaj"}
                          </span>
                          <span>
                            {(job.detected_language || job.source_language).toUpperCase()} →{" "}
                            {job.task_type === "subtitle_only"
                              ? (job.subtitle_target_language || "uz").toUpperCase()
                              : "UZ"}
                          </span>
                          <span>
                            {job.dub_mode === "multi_speaker" ? "Ko‘p ovozli" : "1-Diktor"}
                          </span>
                          {job.duration_sec > 0 && (
                            <span className="flex items-center gap-1">
                              <Clock className="h-3 w-3" />
                              {formatTimecode(job.duration_sec)}
                            </span>
                          )}
                        </div>
                      </div>

                      <div className="flex items-center gap-1">
                        {job.status === "completed" && (
                          <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                        )}
                        {job.status === "failed" && (
                          <XCircle className="h-4 w-4 text-rose-400" />
                        )}
                        {job.status === "paused" && (
                          <PauseCircle className="h-4 w-4 text-orange-400" />
                        )}
                        <button
                          type="button"
                          onClick={() => handleDelete(job.id)}
                          title="O‘chirish"
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-800 hover:text-rose-400"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </div>

                    {/* Progress bar */}
                    <div className="mt-3">
                      <div className="mb-1 flex items-center justify-between text-[11px]">
                        <span className="truncate text-slate-400">{job.stage_message}</span>
                        <span className="font-mono font-semibold text-amber-300">
                          {Math.round(job.progress)}%
                        </span>
                      </div>
                      <div className="h-1.5 overflow-hidden rounded-full bg-slate-800">
                        <div
                          className={`h-full rounded-full transition-all duration-500 ${
                            job.status === "completed"
                              ? "bg-emerald-400"
                              : job.status === "failed"
                                ? "bg-rose-500"
                                : "bg-gradient-to-r from-amber-400 to-violet-500"
                          }`}
                          style={{ width: `${Math.max(2, Math.min(100, job.progress))}%` }}
                        />
                      </div>
                    </div>

                    <div className="mt-3 flex items-center justify-between gap-2">
                      {job.status === "paused" || job.status === "failed" ? (
                        <button
                          type="button"
                          onClick={() => api.resumeJob(job.id).then(loadAll)}
                          className="flex items-center gap-1 rounded-lg bg-amber-400/15 px-2.5 py-1.5 text-xs font-semibold text-amber-300 hover:bg-amber-400/25"
                        >
                          <Play className="h-3.5 w-3.5" />
                          Davom ettirish
                        </button>
                      ) : (
                        <span className="text-[11px] text-slate-500">
                          {job.total_chunks > 1
                            ? `Bo‘laklar: ${job.completed_chunks}/${job.total_chunks}`
                            : job.output_format.toUpperCase()}
                        </span>
                      )}

                      <Link
                        href={`/job?id=${job.id}`}
                        className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white transition hover:border-amber-400/50 hover:text-amber-300"
                      >
                        <span>Studiyani ochish</span>
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Link>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </section>

      <LocalFileModal
        open={browseOpen}
        onClose={() => setBrowseOpen(false)}
        onSelect={(path, name) => {
          setSourcePath(path);
          if (!title) setTitle(name.replace(/\.[^.]+$/, ""));
        }}
      />
    </div>
  );
}
