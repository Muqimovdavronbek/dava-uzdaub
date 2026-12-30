"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Clock,
  Download,
  FileText,
  HardDrive,
  Languages,
  Loader2,
  Plus,
  SlidersHorizontal,
  Sparkles,
  Subtitles,
  Trash2,
  Upload,
} from "lucide-react";
import { api, DEFAULT_SUBTITLE_STYLES, formatTimecode, getDownloadUrl } from "@/lib/api";
import type {
  GlossaryEntry,
  JobRecord,
  OutputFormat,
  SourceLanguage,
  SubtitleBurnMode,
  SubtitleLangMode,
  SubtitlePosition,
  SubtitleStyle,
  SubtitleStyleOption,
  TargetLanguage,
} from "@/lib/types";
import { LocalFileModal } from "@/components/LocalFileModal";

const SOURCE_LANGS: { code: SourceLanguage; label: string; badge: string }[] = [
  { code: "auto", label: "Avto", badge: "AUTO" },
  { code: "zh", label: "Xitoy", badge: "ZH" },
  { code: "en", label: "Ingliz", badge: "EN" },
  { code: "ru", label: "Rus", badge: "RU" },
  { code: "ko", label: "Koreys", badge: "KO" },
];

const TARGET_LANGS: { code: TargetLanguage; label: string; badge: string; sample: string }[] = [
  {
    code: "uz",
    label: "O‘zbekcha",
    badge: "UZ",
    sample: "Buyuk sarguzasht aynan shu kecha boshlanadi!",
  },
  {
    code: "en",
    label: "Inglizcha",
    badge: "EN",
    sample: "The great adventure begins right tonight!",
  },
  {
    code: "ru",
    label: "Ruscha",
    badge: "RU",
    sample: "Великое приключение начинается сегодня вечером!",
  },
  {
    code: "ko",
    label: "Koreyscha",
    badge: "KO",
    sample: "위대한 모험이 바로 오늘 밤 시작됩니다!",
  },
  {
    code: "zh",
    label: "Xitoycha",
    badge: "ZH",
    sample: "伟大的冒险就在今晚开始！",
  },
];

const QUICK_PAIRS: { label: string; src: SourceLanguage; tgt: TargetLanguage }[] = [
  { label: "Xitoy → O‘zbek", src: "zh", tgt: "uz" },
  { label: "Xitoy → Ingliz", src: "zh", tgt: "en" },
  { label: "Ingliz → O‘zbek", src: "en", tgt: "uz" },
  { label: "Koreys → O‘zbek", src: "ko", tgt: "uz" },
  { label: "Koreys → Ingliz", src: "ko", tgt: "en" },
  { label: "Rus → O‘zbek", src: "ru", tgt: "uz" },
];

const SOURCE_SAMPLES: Record<SourceLanguage, string> = {
  auto: "你好，英雄们，我们的冒险现在开始！",
  zh: "你好，英雄们，我们的冒险现在开始！",
  en: "Hello heroes, our great adventure begins now!",
  ru: "Привет, герои, наше великое приключение начинается!",
  ko: "안녕하세요, 우리의 위대한 모험이 지금 시작됩니다!",
};

export default function AutoSubtitlesPage() {
  const [jobs, setJobs] = useState<JobRecord[]>([]);
  const [subStyles, setSubStyles] = useState<SubtitleStyleOption[]>(DEFAULT_SUBTITLE_STYLES);
  const [proReady, setProReady] = useState(false);

  const [sourcePath, setSourcePath] = useState("");
  const [title, setTitle] = useState("");
  const [sourceLanguage, setSourceLanguage] = useState<SourceLanguage>("zh");
  const [targetLanguage, setTargetLanguage] = useState<TargetLanguage>("uz");
  const [subtitleLangMode, setSubtitleLangMode] = useState<SubtitleLangMode>("translated");
  const [subtitleStyle, setSubtitleStyle] = useState<SubtitleStyle>("cinema_gold");
  const [fontSize, setFontSize] = useState<number>(52);
  const [position, setPosition] = useState<SubtitlePosition>("bottom");
  const [subtitleMode, setSubtitleMode] = useState<SubtitleBurnMode>("files_only");
  const [outputFormat, setOutputFormat] = useState<OutputFormat>("mkv");
  const [whisperModel, setWhisperModel] = useState("base");
  const [glossary, setGlossary] = useState<GlossaryEntry[]>([]);
  const [showGlossary, setShowGlossary] = useState(false);

  const [browseOpen, setBrowseOpen] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const loadAll = async () => {
    try {
      const [h, p, j, s] = await Promise.all([
        api.health(),
        api.presets(),
        api.listJobs(),
        api.getSettings(),
      ]);
      setProReady(h.pro_gemini_ready);
      setSubStyles(p.subtitle_styles);
      setJobs(j.filter((item) => item.task_type === "subtitle_only"));
      setWhisperModel(s.whisper_model || "base");
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadAll();
    const t = setInterval(() => {
      api
        .listJobs()
        .then((j) => setJobs(j.filter((item) => item.task_type === "subtitle_only")))
        .catch(() => {});
    }, 3500);
    return () => clearInterval(t);
  }, []);

  const handleFileUpload = async (file: File) => {
    setUploading(true);
    setError("");
    try {
      const res = await api.uploadVideo(file);
      setSourcePath(res.source_path);
      if (!title) setTitle(file.name.replace(/\.[^.]+$/, ""));
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Yuklashda xatolik");
    } finally {
      setUploading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!sourcePath.trim()) {
      setError("Avval video faylini yuklang yoki kompyuterdan tanlang.");
      return;
    }
    setSubmitting(true);
    setError("");
    try {
      await api.createSubtitleJob({
        title: title.trim() || undefined,
        source_path: sourcePath.trim(),
        source_language: sourceLanguage,
        subtitle_target_language: targetLanguage,
        subtitle_lang_mode: subtitleLangMode,
        subtitle_style: subtitleStyle,
        subtitle_font_size: fontSize,
        subtitle_position: position,
        subtitle_mode: subtitleMode,
        output_format: outputFormat,
        engine_mode: proReady ? "pro" : "free",
        whisper_model: whisperModel,
        glossary: glossary.filter((g) => g.source_term.trim() && g.uzbek_term.trim()),
      });
      setSourcePath("");
      setTitle("");
      await loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Subtitr yaratishni boshlab bo‘lmadi");
    } finally {
      setSubmitting(false);
    }
  };

  const targetMeta = TARGET_LANGS.find((t) => t.code === targetLanguage) || TARGET_LANGS[0];
  const previewScaleClass =
    fontSize <= 44 ? "text-xs sm:text-sm" : fontSize >= 60 ? "text-base sm:text-lg" : "text-sm sm:text-base";

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      {/* LEFT: Standalone Subtitle Generator & Customizer */}
      <section className="lg:col-span-7">
        <form
          onSubmit={handleSubmit}
          className="rounded-2xl border border-sky-500/25 bg-[#0f131f]/90 p-5 shadow-2xl sm:p-6"
        >
          <div className="mb-5 flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="flex items-center gap-2">
                <Subtitles className="h-5 w-5 text-sky-400" />
                <h1 className="text-xl font-bold text-white">
                  Avtomatik Subtitr Yaratish va Sozlash
                </h1>
              </div>
              <p className="mt-1 text-xs text-slate-400">
                Xitoy → Ingliz/O‘zbek, Ingliz → O‘zbek va barcha tillar juftligida audiodan tayyor ASS + SRT subtitr yaratadi
              </p>
            </div>
            <span className="rounded-full border border-sky-400/30 bg-sky-400/10 px-3 py-1 text-xs font-medium text-sky-300">
              Alohida Funksiya
            </span>
          </div>

          {error && (
            <div className="mb-4 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
              {error}
            </div>
          )}

          {/* 1. Video picker */}
          <div className="mb-5 space-y-2.5">
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              1. Video Fayl (Subtitri bo‘lmasa ham o‘zi chiqaradi)
            </label>
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
              <button
                type="button"
                onClick={() => setBrowseOpen(true)}
                className="flex items-center justify-center gap-2 rounded-xl border border-sky-400/40 bg-sky-400/10 px-4 py-3.5 text-sm font-semibold text-sky-200 transition hover:bg-sky-400/20"
              >
                <HardDrive className="h-4 w-4" />
                <span>Kompyuterdan tanlash (1–2 soatlik)</span>
              </button>

              <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-slate-700 bg-slate-900/80 px-4 py-3.5 text-sm font-medium text-slate-200 transition hover:border-slate-600 hover:bg-slate-800">
                {uploading ? (
                  <Loader2 className="h-4 w-4 animate-spin text-sky-400" />
                ) : (
                  <Upload className="h-4 w-4 text-sky-400" />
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
                placeholder="Video fayl yo‘li (/home/admin3011/Videos/anime.mp4)"
                className="rounded-xl border border-slate-800 bg-slate-950 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 outline-none focus:border-sky-400"
              />
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Loyiha nomi (ixtiyoriy)"
                className="rounded-xl border border-slate-800 bg-slate-950 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 outline-none focus:border-sky-400"
              />
            </div>
          </div>

          {/* 2. Language Pair Configurator */}
          <div className="mb-5 space-y-3 rounded-xl border border-slate-800/90 bg-slate-950/60 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-300">
                <Languages className="h-4 w-4 text-sky-400" />
                2. Tillarni Sozlash (Asl Til → Subtitr Tili)
              </label>
              <span className="rounded bg-sky-500/15 px-2 py-0.5 font-mono text-[11px] font-bold text-sky-300">
                {sourceLanguage.toUpperCase()} →{" "}
                {subtitleLangMode === "source_only"
                  ? sourceLanguage.toUpperCase()
                  : targetLanguage.toUpperCase()}
              </span>
            </div>

            {/* Quick Presets */}
            <div className="flex flex-wrap gap-1.5">
              {QUICK_PAIRS.map((pair) => {
                const active =
                  sourceLanguage === pair.src &&
                  targetLanguage === pair.tgt &&
                  subtitleLangMode !== "source_only";
                return (
                  <button
                    key={pair.label}
                    type="button"
                    onClick={() => {
                      setSourceLanguage(pair.src);
                      setTargetLanguage(pair.tgt);
                      if (subtitleLangMode === "source_only") setSubtitleLangMode("translated");
                    }}
                    className={`rounded-full border px-2.5 py-1 text-[11px] font-semibold transition ${
                      active
                        ? "border-sky-400 bg-sky-400/20 text-sky-200"
                        : "border-slate-800 bg-slate-900 text-slate-400 hover:border-slate-700 hover:text-slate-200"
                    }`}
                  >
                    {pair.label}
                  </button>
                );
              })}
            </div>

            {/* Source Language Row */}
            <div>
              <span className="mb-1.5 block text-[11px] font-medium text-slate-400">
                Kino / Anime asl tili:
              </span>
              <div className="grid grid-cols-5 gap-1.5">
                {SOURCE_LANGS.map((lang) => (
                  <button
                    key={lang.code}
                    type="button"
                    onClick={() => setSourceLanguage(lang.code)}
                    className={`rounded-lg border px-2 py-2 text-center text-xs font-semibold transition ${
                      sourceLanguage === lang.code
                        ? "border-sky-400 bg-sky-400/15 text-sky-200"
                        : "border-slate-800 bg-slate-900/70 text-slate-400 hover:border-slate-700"
                    }`}
                  >
                    <span className="block text-[9px] opacity-70">{lang.badge}</span>
                    <span>{lang.label}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* Target Subtitle Language Row */}
            {subtitleLangMode !== "source_only" && (
              <div>
                <span className="mb-1.5 block text-[11px] font-medium text-slate-400">
                  Subtitr qaysi tilda chiqsin?
                </span>
                <div className="grid grid-cols-5 gap-1.5">
                  {TARGET_LANGS.map((lang) => (
                    <button
                      key={lang.code}
                      type="button"
                      onClick={() => setTargetLanguage(lang.code)}
                      className={`rounded-lg border px-2 py-2 text-center text-xs font-semibold transition ${
                        targetLanguage === lang.code
                          ? "border-amber-400 bg-amber-400/15 text-amber-200"
                          : "border-slate-800 bg-slate-900/70 text-slate-400 hover:border-slate-700"
                      }`}
                    >
                      <span className="block text-[9px] opacity-70">{lang.badge}</span>
                      <span>{lang.label}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Display Mode */}
            <div className="grid grid-cols-1 gap-2 pt-1 sm:grid-cols-3">
              {[
                {
                  id: "translated" as SubtitleLangMode,
                  title: `Faqat ${targetMeta.label}`,
                  desc: `Tanlangan ${targetMeta.label.toLowerCase()} subtitr`,
                },
                {
                  id: "bilingual" as SubtitleLangMode,
                  title: `Ikki tilli (${targetMeta.badge} + Asl)`,
                  desc: "Tepada tarjima, pastda asl til",
                },
                {
                  id: "source_only" as SubtitleLangMode,
                  title: "Faqat Asl Til",
                  desc: "Tarjimasiz asl nutq subtitri",
                },
              ].map((m) => (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => setSubtitleLangMode(m.id)}
                  className={`rounded-lg border p-2.5 text-left transition ${
                    subtitleLangMode === m.id
                      ? "border-sky-400 bg-sky-500/15"
                      : "border-slate-800 bg-slate-900/60 hover:border-slate-700"
                  }`}
                >
                  <div className="text-xs font-bold text-white">{m.title}</div>
                  <p className="mt-0.5 text-[11px] text-slate-400">{m.desc}</p>
                </button>
              ))}
            </div>
          </div>

          {/* 3. Visual Subtitle Customizer + Live 16:9 Preview */}
          <div className="mb-5 space-y-3 rounded-xl border border-slate-800 bg-gradient-to-b from-slate-900/90 to-slate-950 p-4">
            <div className="flex items-center justify-between text-xs">
              <span className="flex items-center gap-1.5 font-semibold text-slate-200">
                <SlidersHorizontal className="h-3.5 w-3.5 text-amber-400" />
                3. Subtitr Ko‘rinishini Sozlash (16:9 Jonli Namuna)
              </span>
              <span className="font-mono text-[11px] text-sky-300">
                {fontSize}px · {position === "top" ? "Tepada" : "Pastda"}
              </span>
            </div>

            <div
              className={`flex h-28 flex-col items-center rounded-lg border border-slate-800/80 bg-[#080d18] px-3 py-3 text-center ${
                position === "top" ? "justify-start" : "justify-end"
              }`}
            >
              <div
                className={`${previewScaleClass} ${
                  subtitleStyle === "cinema_gold"
                    ? "px-2 font-bold text-[#F8D86B] drop-shadow-[0_2px_2px_rgba(0,0,0,0.95)]"
                    : subtitleStyle === "anime_clean"
                      ? "px-2 font-bold text-white drop-shadow-[0_2px_3px_rgba(0,0,0,1)]"
                      : "rounded bg-black/80 px-3 py-1 font-medium text-white"
                }`}
              >
                {subtitleLangMode === "source_only"
                  ? SOURCE_SAMPLES[sourceLanguage]
                  : targetMeta.sample}
              </div>
              {subtitleLangMode === "bilingual" && (
                <div className="mt-1 text-xs text-slate-300/90">
                  {SOURCE_SAMPLES[sourceLanguage]}
                </div>
              )}
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div>
                <label className="mb-1 block text-[11px] font-medium text-slate-400">
                  Dizayn Uslubi
                </label>
                <select
                  value={subtitleStyle}
                  onChange={(e) => setSubtitleStyle(e.target.value as SubtitleStyle)}
                  className="w-full rounded-lg border border-slate-800 bg-slate-950 px-2.5 py-2 text-xs text-white"
                >
                  {subStyles.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-1 block text-[11px] font-medium text-slate-400">
                  Shrift O‘lchami ({fontSize}px)
                </label>
                <select
                  value={fontSize}
                  onChange={(e) => setFontSize(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-800 bg-slate-950 px-2.5 py-2 text-xs text-white"
                >
                  <option value={42}>Kichik (42px)</option>
                  <option value={52}>O‘rta · Tavsiya (52px)</option>
                  <option value={64}>Katta (64px)</option>
                </select>
              </div>

              <div>
                <label className="mb-1 block text-[11px] font-medium text-slate-400">
                  Ekrandagi Joyi
                </label>
                <select
                  value={position}
                  onChange={(e) => setPosition(e.target.value as SubtitlePosition)}
                  className="w-full rounded-lg border border-slate-800 bg-slate-950 px-2.5 py-2 text-xs text-white"
                >
                  <option value="bottom">Pastda (Standart)</option>
                  <option value="top">Tepada (Pastda xitoy yozuv bo‘lsa)</option>
                </select>
              </div>
            </div>
          </div>

          {/* 4. Export & Whisper Settings */}
          <div className="mb-5 grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-400">
                Natija Turi
              </label>
              <select
                value={subtitleMode}
                onChange={(e) => setSubtitleMode(e.target.value as SubtitleBurnMode)}
                className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-white"
              >
                <option value="files_only">Faqat SRT + ASS fayllar (Eng tez)</option>
                <option value="soft">16:9 Video + Yumshoq subtitr</option>
                <option value="hard">16:9 Video + Chizilgan Hardsub</option>
              </select>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-400">
                Whisper CPU Aniqligi
              </label>
              <select
                value={whisperModel}
                onChange={(e) => setWhisperModel(e.target.value)}
                className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-white"
              >
                <option value="tiny">tiny (eng tez)</option>
                <option value="base">base (tavsiya · 8GB RAM)</option>
                <option value="small">small (yuqori aniqlik)</option>
              </select>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-400">
                Video Konteyner
              </label>
              <select
                value={outputFormat}
                disabled={subtitleMode === "files_only"}
                onChange={(e) => setOutputFormat(e.target.value as OutputFormat)}
                className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-white disabled:opacity-40"
              >
                <option value="mkv">MKV (ASS + asl sifat)</option>
                <option value="mp4">MP4 (Universal)</option>
              </select>
            </div>
          </div>

          {/* Glossary */}
          <div className="mb-5">
            <button
              type="button"
              onClick={() => setShowGlossary((v) => !v)}
              className="flex items-center gap-2 text-xs font-semibold text-slate-300 hover:text-sky-300"
            >
              <BookOpen className="h-4 w-4 text-sky-400" />
              <span>Qahramonlar ismlari glossariysi ({glossary.length})</span>
            </button>
            {showGlossary && (
              <div className="mt-2 space-y-2 rounded-xl border border-slate-800 bg-slate-950/70 p-3">
                {glossary.map((item, idx) => (
                  <div key={idx} className="flex gap-2">
                    <input
                      value={item.source_term}
                      onChange={(e) =>
                        setGlossary((prev) =>
                          prev.map((g, i) => (i === idx ? { ...g, source_term: e.target.value } : g))
                        )
                      }
                      placeholder="Asl ism"
                      className="flex-1 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-xs text-white"
                    />
                    <input
                      value={item.uzbek_term}
                      onChange={(e) =>
                        setGlossary((prev) =>
                          prev.map((g, i) => (i === idx ? { ...g, uzbek_term: e.target.value } : g))
                        )
                      }
                      placeholder="Tarjimadagi yozilishi"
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
                  <span>Atama qo‘shish</span>
                </button>
              </div>
            )}
          </div>

          <button
            type="submit"
            disabled={submitting || uploading}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-sky-400 to-indigo-500 px-5 py-3.5 text-sm font-bold text-slate-950 shadow-lg shadow-sky-500/20 transition hover:brightness-105 disabled:opacity-50"
          >
            {submitting ? (
              <Loader2 className="h-5 w-5 animate-spin" />
            ) : (
              <Sparkles className="h-5 w-5" />
            )}
            <span>
              Subtitr Yaratish ({sourceLanguage.toUpperCase()} →{" "}
              {subtitleLangMode === "source_only"
                ? sourceLanguage.toUpperCase()
                : targetLanguage.toUpperCase()}
              )
            </span>
          </button>
        </form>
      </section>

      {/* RIGHT: Subtitle Jobs History */}
      <section className="lg:col-span-5">
        <div className="rounded-2xl border border-slate-800/90 bg-[#0f131f]/90 p-5 shadow-2xl">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-base font-bold text-white">
              <FileText className="h-4 w-4 text-sky-400" />
              Yaratilgan Subtitrlar ({jobs.length})
            </h2>
            <span className="text-xs text-slate-400">Istalgan til juftligi</span>
          </div>

          {jobs.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-800 py-14 text-center">
              <Subtitles className="mx-auto h-9 w-9 text-slate-600" />
              <p className="mt-2 text-sm font-medium text-slate-300">
                Hali alohida subtitr yaratilmagan
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Masalan: Xitoy anime → Inglizcha yoki O‘zbekcha subtitr tanlab boshlang
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {jobs.map((job) => {
                const tgt = (job.subtitle_target_language || "uz").toUpperCase();
                const src = (job.detected_language || job.source_language).toUpperCase();
                return (
                  <div
                    key={job.id}
                    className="rounded-xl border border-slate-800 bg-slate-950/75 p-4"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <Link
                          href={`/job?id=${job.id}`}
                          className="block truncate text-sm font-bold text-white hover:text-sky-300"
                        >
                          {job.title}
                        </Link>
                        <div className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-slate-400">
                          <span className="rounded-full bg-sky-500/15 px-2 py-0.5 font-mono font-semibold text-sky-300">
                            {job.subtitle_lang_mode === "source_only"
                              ? `${src} (Asl)`
                              : job.subtitle_lang_mode === "bilingual"
                                ? `${src} → ${tgt}+${src}`
                                : `${src} → ${tgt}`}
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
                        <button
                          type="button"
                          onClick={() => api.deleteJob(job.id).then(loadAll)}
                          className="rounded-lg p-1 text-slate-500 hover:text-rose-400"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </div>

                    <div className="mt-3">
                      <div className="mb-1 flex justify-between text-[11px]">
                        <span className="truncate text-slate-400">{job.stage_message}</span>
                        <span className="font-mono font-semibold text-sky-300">
                          {Math.round(job.progress)}%
                        </span>
                      </div>
                      <div className="h-1.5 overflow-hidden rounded-full bg-slate-800">
                        <div
                          className={`h-full rounded-full transition-all ${
                            job.status === "completed"
                              ? "bg-emerald-400"
                              : "bg-gradient-to-r from-sky-400 to-indigo-500"
                          }`}
                          style={{ width: `${Math.max(2, Math.min(100, job.progress))}%` }}
                        />
                      </div>
                    </div>

                    <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5">
                        {job.status === "completed" && (
                          <>
                            <a
                              href={getDownloadUrl(job.id, "srt")}
                              download
                              className="flex items-center gap-1 rounded-lg bg-slate-800 px-2.5 py-1 text-[11px] font-semibold text-slate-200 hover:bg-slate-700"
                            >
                              <Download className="h-3 w-3" />
                              SRT
                            </a>
                            <a
                              href={getDownloadUrl(job.id, "ass")}
                              download
                              className="flex items-center gap-1 rounded-lg bg-sky-500/20 px-2.5 py-1 text-[11px] font-semibold text-sky-200 hover:bg-sky-500/30"
                            >
                              <Download className="h-3 w-3" />
                              ASS
                            </a>
                          </>
                        )}
                      </div>

                      <Link
                        href={`/job?id=${job.id}`}
                        className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:border-sky-400/50 hover:text-sky-300"
                      >
                        <span>Sozlash / Tahrirlash</span>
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
