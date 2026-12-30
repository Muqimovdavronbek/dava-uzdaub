"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  ArrowLeft,
  Check,
  Download,
  Loader2,
  Pause,
  Play,
  RefreshCw,
  Save,
  Search,
  Subtitles,
  Users,
  Volume2,
} from "lucide-react";
import { api, DEFAULT_VOICES, formatTimecode, getDownloadUrl, getWsUrl } from "@/lib/api";
import type { JobRecord, SegmentItem, SpeakerProfile, VoicePreset } from "@/lib/types";

const EMOTIONS = [
  { id: "neutral", label: "Oddiy" },
  { id: "happy", label: "Quvnoq" },
  { id: "excited", label: "Hayajonli / Anime" },
  { id: "angry", label: "Jahldor / Keskin" },
  { id: "sad", label: "G‘amgin" },
  { id: "whisper", label: "Pichirlash" },
];

function JobEditorInner() {
  const searchParams = useSearchParams();
  const id = searchParams.get("id") || "";

  const [job, setJob] = useState<JobRecord | null>(null);
  const [segments, setSegments] = useState<SegmentItem[]>([]);
  const [voices, setVoices] = useState<VoicePreset[]>(DEFAULT_VOICES);
  const [search, setSearch] = useState("");
  const [videoTab, setVideoTab] = useState<"dubbed" | "source">("dubbed");
  const [savingSegId, setSavingSegId] = useState<number | null>(null);
  const [savedSegId, setSavedSegId] = useState<number | null>(null);
  const [previewingSegId, setPreviewingSegId] = useState<number | null>(null);
  const [dirtyCount, setDirtyCount] = useState(0);
  const [error, setError] = useState("");
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const loadData = async () => {
    if (!id) {
      setError("Loyiha ID ko‘rsatilmagan");
      return;
    }
    try {
      const [j, segs, pr] = await Promise.all([
        api.getJob(id),
        api.getSegments(id),
        api.presets(),
      ]);
      setJob(j);
      setSegments(segs);
      if (pr.voices.length > 0) setVoices(pr.voices);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Ma‘lumot yuklanmadi");
    }
  };

  useEffect(() => {
    if (!id) return;
    loadData();
    let ws: WebSocket | null = null;
    try {
      ws = new WebSocket(getWsUrl(id));
      ws.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data);
          if (msg.type === "ping") return;
          setJob((prev) => (prev ? { ...prev, ...msg } : prev));
          if (
            msg.status === "completed" ||
            msg.status === "translating" ||
            msg.status === "synthesizing"
          ) {
            api.getJob(id).then(setJob).catch(() => {});
            api.getSegments(id).then(setSegments).catch(() => {});
          }
        } catch {
          // ignore
        }
      };
    } catch {
      // ignore ws failure
    }
    return () => ws?.close();
  }, [id]);

  const handleSaveSegment = async (seg: SegmentItem) => {
    setSavingSegId(seg.id);
    try {
      const updated = await api.updateSegment(id, seg.id, {
        uzbek_text: seg.uzbek_text,
        speaker_id: seg.speaker_id,
        emotion: seg.emotion,
      });
      setSegments((prev) => prev.map((s) => (s.id === seg.id ? updated : s)));
      setDirtyCount((c) => c + 1);
      setSavedSegId(seg.id);
      setTimeout(() => setSavedSegId(null), 1500);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Saqlashda xatolik");
    } finally {
      setSavingSegId(null);
    }
  };

  const handlePreviewSegment = async (segId: number) => {
    setPreviewingSegId(segId);
    try {
      const url = await api.previewSegment(id, segId);
      if (audioRef.current) audioRef.current.pause();
      const audio = new Audio(url);
      audioRef.current = audio;
      await audio.play();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Ovoz namunasini tinglab bo‘lmadi");
    } finally {
      setPreviewingSegId(null);
    }
  };

  const handleSpeakerChange = async (sp: SpeakerProfile, voicePreset: string) => {
    try {
      await api.updateSpeaker(id, sp.speaker_id, { voice_preset: voicePreset });
      setJob((prev) =>
        prev
          ? {
              ...prev,
              speakers: prev.speakers?.map((item) =>
                item.speaker_id === sp.speaker_id
                  ? { ...item, voice_preset: voicePreset }
                  : item
              ),
            }
          : prev
      );
      setDirtyCount((c) => c + 1);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Qahramon ovozini saqlab bo‘lmadi");
    }
  };

  const handleRerender = async () => {
    setDirtyCount(0);
    await api.rerenderJob(id);
    loadData();
  };

  const handleUpgradeToDubbing = async () => {
    try {
      await api.upgradeToDubbing(id, {
        dub_mode: "multi_speaker",
        narrator_preset: "cinema_baritone",
        ducking_level: 0.22,
        subtitle_mode: "soft",
        output_format: "mkv",
      });
      await loadData();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Dublyajga o‘tkazishda xatolik");
    }
  };

  if (!job) {
    return (
      <div className="flex min-h-[50vh] flex-col items-center justify-center gap-3 text-slate-400">
        {error ? (
          <>
            <span className="text-rose-400">{error}</span>
            <Link href="/" className="text-xs text-amber-300 underline">
              Bosh sahifaga qaytish
            </Link>
          </>
        ) : (
          <Loader2 className="h-6 w-6 animate-spin text-amber-400" />
        )}
      </div>
    );
  }

  const isWorking = !["completed", "paused", "failed"].includes(job.status);
  const filteredSegments = search.trim()
    ? segments.filter(
        (s) =>
          s.uzbek_text.toLowerCase().includes(search.toLowerCase()) ||
          s.source_text.toLowerCase().includes(search.toLowerCase())
      )
    : segments;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-[#0f131f]/90 p-5">
        <div className="min-w-0">
          <Link
            href="/"
            className="mb-1.5 inline-flex items-center gap-1 text-xs font-medium text-slate-400 hover:text-amber-300"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Barcha loyihalarga qaytish
          </Link>
          <h1 className="truncate text-xl font-bold text-white">{job.title}</h1>
          <p className="mt-0.5 text-xs text-slate-400">
            {(job.detected_language || job.source_language).toUpperCase()} →{" "}
            {job.task_type === "subtitle_only"
              ? (job.subtitle_target_language || "uz").toUpperCase()
              : "UZ"}{" "}
            · {job.width}×{job.height} · {formatTimecode(job.duration_sec)} ·{" "}
            {job.task_type === "subtitle_only"
              ? "Alohida Subtitr Yaratish"
              : job.dub_mode === "multi_speaker"
                ? "Ko‘p ovozli dublyaj"
                : "1-Diktor studiya"}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {isWorking ? (
            <button
              type="button"
              onClick={() => api.pauseJob(id)}
              className="flex items-center gap-1.5 rounded-xl border border-orange-500/40 bg-orange-500/15 px-3.5 py-2 text-xs font-semibold text-orange-200 hover:bg-orange-500/25"
            >
              <Pause className="h-4 w-4" />
              Pauza (Checkpoint)
            </button>
          ) : (
            <>
              {(job.status === "paused" || job.status === "failed") && (
                <button
                  type="button"
                  onClick={() => api.resumeJob(id).then(loadData)}
                  className="flex items-center gap-1.5 rounded-xl bg-amber-400 px-3.5 py-2 text-xs font-bold text-slate-950 hover:brightness-105"
                >
                  <Play className="h-4 w-4" />
                  To‘xtagan joydan davom ettirish
                </button>
              )}
              {segments.length > 0 && (
                <button
                  type="button"
                  onClick={handleRerender}
                  className={`flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                    dirtyCount > 0
                      ? "bg-gradient-to-r from-amber-400 to-orange-500 text-slate-950 shadow-lg shadow-amber-500/20"
                      : "border border-slate-700 bg-slate-900 text-slate-200 hover:border-amber-400/50"
                  }`}
                >
                  <RefreshCw className="h-4 w-4" />
                  {dirtyCount > 0
                    ? `O‘zgarishlarni Qayta Yig‘ish (${dirtyCount})`
                    : "Qayta Yig‘ish (Re-render)"}
                </button>
              )}
            </>
          )}
        </div>
      </div>

      {/* Live Progress */}
      <div className="rounded-2xl border border-slate-800 bg-[#0f131f]/80 p-4">
        <div className="mb-2 flex items-center justify-between text-xs">
          <span className="font-medium text-slate-200">{job.stage_message}</span>
          <span className="font-mono font-bold text-amber-300">
            {Math.round(job.progress)}%
          </span>
        </div>
        <div className="h-2 overflow-hidden rounded-full bg-slate-800">
          <div
            className={`h-full rounded-full transition-all duration-500 ${
              job.status === "completed"
                ? "bg-emerald-400"
                : job.status === "failed"
                  ? "bg-rose-500"
                  : "bg-gradient-to-r from-amber-400 via-orange-400 to-violet-500"
            }`}
            style={{ width: `${Math.max(2, Math.min(100, job.progress))}%` }}
          />
        </div>
        {job.error_message && (
          <p className="mt-2 text-xs text-rose-300">{job.error_message}</p>
        )}
      </div>

      {/* 16:9 Player + Side Panel */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-3 lg:col-span-8">
          <div className="overflow-hidden rounded-2xl border border-slate-800 bg-black shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-800/80 bg-[#0f131f] px-4 py-2.5">
              <div className="flex gap-1.5">
                <button
                  type="button"
                  onClick={() => setVideoTab("dubbed")}
                  disabled={job.status !== "completed" || !job.output_video_path}
                  className={`rounded-lg px-3 py-1 text-xs font-semibold transition ${
                    videoTab === "dubbed" && job.status === "completed" && job.output_video_path
                      ? "bg-amber-400 text-slate-950"
                      : "text-slate-400 hover:text-white disabled:opacity-40"
                  }`}
                >
                  Tayyor Video
                </button>
                <button
                  type="button"
                  onClick={() => setVideoTab("source")}
                  className={`rounded-lg px-3 py-1 text-xs font-semibold transition ${
                    videoTab === "source" || job.status !== "completed" || !job.output_video_path
                      ? "bg-slate-800 text-white"
                      : "text-slate-400 hover:text-white"
                  }`}
                >
                  Asl Video
                </button>
              </div>
              <span className="text-[11px] text-slate-400">Dava Uzdaub · 16:9 Preview</span>
            </div>

            <div className="aspect-video w-full bg-black">
              <video
                key={`${job.id}-${videoTab}-${job.updated_at}`}
                controls
                className="h-full w-full"
                src={
                  videoTab === "dubbed" && job.status === "completed" && job.output_video_path
                    ? getDownloadUrl(job.id, "video")
                    : getDownloadUrl(job.id, "source")
                }
              />
            </div>
            {job.status === "completed" && job.output_audio_path && (
              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-800/80 bg-[#0f131f] px-4 py-2.5">
                <span className="text-xs text-slate-400">
                  {job.output_format === "mkv"
                    ? "MKV (Dual-Audio + ASS) faylni VLC/MPV pleyerda oching. Dublyaj ovozini shu yerda tinglash:"
                    : "Tayyor o‘zbekcha dublyaj audio treki:"}
                </span>
                <audio
                  controls
                  className="h-8 max-w-xs"
                  src={getDownloadUrl(job.id, "audio")}
                />
              </div>
            )}
          </div>

          {job.status === "completed" && (
            <div className="flex flex-wrap items-center gap-2.5 rounded-2xl border border-emerald-500/30 bg-emerald-500/5 p-3.5">
              {job.output_video_path && (
                <a
                  href={getDownloadUrl(job.id, "video")}
                  download
                  className="flex items-center gap-2 rounded-xl bg-emerald-500 px-4 py-2 text-xs font-bold text-slate-950 transition hover:bg-emerald-400"
                >
                  <Download className="h-4 w-4" />
                  Tayyor 16:9 Video ({job.output_format.toUpperCase()})
                </a>
              )}
              <a
                href={getDownloadUrl(job.id, "ass")}
                download
                className="flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-semibold text-amber-300 hover:bg-slate-800"
              >
                <Subtitles className="h-4 w-4" />
                ASS Subtitr
              </a>
              <a
                href={getDownloadUrl(job.id, "srt")}
                download
                className="flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-800"
              >
                <Subtitles className="h-4 w-4" />
                SRT Subtitr
              </a>
              {job.output_audio_path && (
                <a
                  href={getDownloadUrl(job.id, "audio")}
                  download
                  className="flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-semibold text-violet-300 hover:bg-slate-800"
                >
                  <Volume2 className="h-4 w-4" />
                  Dublyaj Audio (WAV)
                </a>
              )}
              {job.task_type === "subtitle_only" && (
                <button
                  type="button"
                  onClick={handleUpgradeToDubbing}
                  className="ml-auto flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-amber-400 to-orange-500 px-4 py-2 text-xs font-bold text-slate-950 shadow-md shadow-amber-500/20 hover:brightness-105"
                >
                  <Volume2 className="h-4 w-4" />
                  Endi O‘zbekcha Dublyaj Ham Qo‘shish
                </button>
              )}
            </div>
          )}
        </div>

        <aside className="rounded-2xl border border-slate-800 bg-[#0f131f]/90 p-4 lg:col-span-4">
          {job.task_type === "subtitle_only" ? (
            <div className="space-y-3">
              <h2 className="flex items-center gap-2 text-sm font-bold text-white">
                <Subtitles className="h-4 w-4 text-sky-400" />
                Subtitr Ko‘rinishi Sozlamalari
              </h2>

              <div>
                <label className="mb-1 block text-[11px] text-slate-400">Dizayn Uslubi</label>
                <select
                  value={job.subtitle_style}
                  onChange={async (e) => {
                    const updated = await api.updateSubtitleSettings(id, {
                      subtitle_style: e.target.value,
                    });
                    setJob((prev) => (prev ? { ...prev, ...updated } : prev));
                    setDirtyCount((c) => c + 1);
                  }}
                  className="w-full rounded-lg border border-slate-800 bg-slate-950 px-2.5 py-2 text-xs text-white"
                >
                  <option value="cinema_gold">Kino Oltin (Cinema Gold)</option>
                  <option value="anime_clean">Anime Studiya (Fansub Clean)</option>
                  <option value="netflix_white">Streaming Quti (Netflix Box)</option>
                </select>
              </div>

              <div>
                <label className="mb-1 block text-[11px] text-slate-400">Shrift O‘lchami</label>
                <select
                  value={job.subtitle_font_size || 52}
                  onChange={async (e) => {
                    const updated = await api.updateSubtitleSettings(id, {
                      subtitle_font_size: Number(e.target.value),
                    });
                    setJob((prev) => (prev ? { ...prev, ...updated } : prev));
                    setDirtyCount((c) => c + 1);
                  }}
                  className="w-full rounded-lg border border-slate-800 bg-slate-950 px-2.5 py-2 text-xs text-white"
                >
                  <option value={42}>Kichik (42px)</option>
                  <option value={52}>O‘rta (52px)</option>
                  <option value={64}>Katta (64px)</option>
                </select>
              </div>

              <div>
                <label className="mb-1 block text-[11px] text-slate-400">Ekrandagi Joyi</label>
                <select
                  value={job.subtitle_position || "bottom"}
                  onChange={async (e) => {
                    const updated = await api.updateSubtitleSettings(id, {
                      subtitle_position: e.target.value,
                    });
                    setJob((prev) => (prev ? { ...prev, ...updated } : prev));
                    setDirtyCount((c) => c + 1);
                  }}
                  className="w-full rounded-lg border border-slate-800 bg-slate-950 px-2.5 py-2 text-xs text-white"
                >
                  <option value="bottom">Pastda (Standart)</option>
                  <option value="top">Tepada</option>
                </select>
              </div>

              <div>
                <label className="mb-1 block text-[11px] text-slate-400">Ko‘rinish Rejimi</label>
                <select
                  value={job.subtitle_lang_mode || "translated"}
                  onChange={async (e) => {
                    const updated = await api.updateSubtitleSettings(id, {
                      subtitle_lang_mode: e.target.value,
                    });
                    setJob((prev) => (prev ? { ...prev, ...updated } : prev));
                    setDirtyCount((c) => c + 1);
                  }}
                  className="w-full rounded-lg border border-slate-800 bg-slate-950 px-2.5 py-2 text-xs text-white"
                >
                  <option value="translated">Faqat tanlangan tilda</option>
                  <option value="bilingual">Ikki tilli (Tarjima + Asl til)</option>
                  <option value="source_only">Faqat asl til</option>
                </select>
              </div>

              <div>
                <label className="mb-1 block text-[11px] text-slate-400">Eksport Rejimi</label>
                <select
                  value={job.subtitle_mode}
                  onChange={async (e) => {
                    const updated = await api.updateSubtitleSettings(id, {
                      subtitle_mode: e.target.value,
                    });
                    setJob((prev) => (prev ? { ...prev, ...updated } : prev));
                    setDirtyCount((c) => c + 1);
                  }}
                  className="w-full rounded-lg border border-slate-800 bg-slate-950 px-2.5 py-2 text-xs text-white"
                >
                  <option value="files_only">Faqat SRT + ASS fayllar</option>
                  <option value="soft">16:9 Video + Yumshoq subtitr</option>
                  <option value="hard">16:9 Video + Chizilgan Hardsub</option>
                </select>
              </div>
            </div>
          ) : (
            <>
              <div className="mb-3 flex items-center justify-between">
                <h2 className="flex items-center gap-2 text-sm font-bold text-white">
                  <Users className="h-4 w-4 text-violet-400" />
                  Qahramonlar Ovozi ({job.speakers?.length || 0})
                </h2>
              </div>

              <div className="space-y-3">
                {(job.speakers || []).map((sp) => (
                  <div
                    key={sp.speaker_id}
                    className="rounded-xl border border-slate-800 bg-slate-950/70 p-3"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-white">{sp.label}</span>
                      <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-400">
                        {sp.line_count} qator · ~{Math.round(sp.avg_pitch_hz)} Hz
                      </span>
                    </div>
                    <select
                      value={sp.voice_preset}
                      onChange={(e) => handleSpeakerChange(sp, e.target.value)}
                      className="mt-2 w-full rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-100 outline-none focus:border-violet-400"
                    >
                      {voices.map((v) => (
                        <option key={v.id} value={v.id}>
                          {v.name}
                        </option>
                      ))}
                    </select>
                  </div>
                ))}
                {(!job.speakers || job.speakers.length === 0) && (
                  <p className="py-8 text-center text-xs text-slate-500">
                    Nutq tahlili tugagach qahramonlar ro‘yxati shu yerda chiqadi.
                  </p>
                )}
              </div>
            </>
          )}
        </aside>
      </div>

      {/* Subtitle Editor */}
      <section className="rounded-2xl border border-slate-800 bg-[#0f131f]/90 p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-white">
              Dialoglar va Subtitr Muharriri ({segments.length} qator)
            </h2>
            <p className="text-xs text-slate-400">
              Istalgan qatorni tahrirlang, ovozini tinglang va “Qayta Yig‘ish” tugmasini bosing
            </p>
          </div>
          <div className="relative w-full sm:w-72">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Dialog ichidan qidirish..."
              className="w-full rounded-xl border border-slate-800 bg-slate-950 py-2 pl-9 pr-3 text-xs text-white outline-none focus:border-amber-400"
            />
          </div>
        </div>

        <div className="max-h-[560px] space-y-2.5 overflow-y-auto pr-1">
          {filteredSegments.map((seg) => (
            <div
              key={seg.id}
              className="segment-row rounded-xl border border-slate-800/90 bg-slate-950/75 p-3.5"
            >
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-[11px]">
                <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-amber-300">
                  {formatTimecode(seg.start_sec)} → {formatTimecode(seg.end_sec)}
                </span>

                <div className="flex flex-wrap items-center gap-2">
                  <select
                    value={seg.speaker_id}
                    onChange={(e) =>
                      setSegments((prev) =>
                        prev.map((s) =>
                          s.id === seg.id ? { ...s, speaker_id: e.target.value } : s
                        )
                      )
                    }
                    className="rounded-lg border border-slate-800 bg-slate-900 px-2 py-1 text-[11px] text-slate-200"
                  >
                    {(job.speakers || []).map((sp) => (
                      <option key={sp.speaker_id} value={sp.speaker_id}>
                        {sp.label}
                      </option>
                    ))}
                  </select>

                  <select
                    value={seg.emotion}
                    onChange={(e) =>
                      setSegments((prev) =>
                        prev.map((s) =>
                          s.id === seg.id ? { ...s, emotion: e.target.value } : s
                        )
                      )
                    }
                    className="rounded-lg border border-slate-800 bg-slate-900 px-2 py-1 text-[11px] text-slate-200"
                  >
                    {EMOTIONS.map((em) => (
                      <option key={em.id} value={em.id}>
                        {em.label}
                      </option>
                    ))}
                  </select>

                  <button
                    type="button"
                    onClick={() => handleSaveSegment(seg)}
                    disabled={savingSegId === seg.id}
                    className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-[11px] font-semibold text-slate-200 hover:border-amber-400 hover:text-amber-300"
                  >
                    {savedSegId === seg.id ? (
                      <Check className="h-3.5 w-3.5 text-emerald-400" />
                    ) : (
                      <Save className="h-3.5 w-3.5" />
                    )}
                    Saqlash
                  </button>

                  {job.task_type !== "subtitle_only" && (
                    <button
                      type="button"
                      onClick={() => handlePreviewSegment(seg.id)}
                      disabled={previewingSegId === seg.id}
                      className="flex items-center gap-1 rounded-lg bg-violet-500/20 px-2.5 py-1 text-[11px] font-semibold text-violet-200 hover:bg-violet-500/30"
                    >
                      {previewingSegId === seg.id ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <Volume2 className="h-3.5 w-3.5" />
                      )}
                      Tinglash
                    </button>
                  )}
                </div>
              </div>

              <p className="mb-1.5 text-xs text-slate-400">{seg.source_text}</p>
              <textarea
                rows={2}
                value={seg.uzbek_text}
                onChange={(e) =>
                  setSegments((prev) =>
                    prev.map((s) =>
                      s.id === seg.id ? { ...s, uzbek_text: e.target.value } : s
                    )
                  )
                }
                className="w-full resize-none rounded-lg border border-slate-800 bg-slate-900/90 px-3 py-2 text-sm text-white outline-none focus:border-amber-400"
              />
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

export default function JobStudioPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-[50vh] items-center justify-center">
          <Loader2 className="h-6 w-6 animate-spin text-amber-400" />
        </div>
      }
    >
      <JobEditorInner />
    </Suspense>
  );
}
