"use client";

import { useEffect, useRef, useState } from "react";
import {
  CheckCircle2,
  KeyRound,
  Loader2,
  Save,
  Server,
  ShieldCheck,
  Volume2,
  XCircle,
} from "lucide-react";
import { api, DEFAULT_VOICES, getApiBase, setApiBase } from "@/lib/api";
import type { StudioSettingsData, VoicePreset } from "@/lib/types";

export default function SettingsPage() {
  const [settings, setSettings] = useState<StudioSettingsData | null>(null);
  const [voices, setVoices] = useState<VoicePreset[]>(DEFAULT_VOICES);
  const [serverUrl, setServerUrl] = useState("");
  const [serverStatus, setServerStatus] = useState<"idle" | "ok" | "err">("idle");
  const [sampleText, setSampleText] = useState(
    "Salom! Men Dava Uzdaub professional o‘zbek dublyaj ovoziman. Kino va animelarni birga jonlantiramiz!"
  );
  const [playingId, setPlayingId] = useState<string | null>(null);
  const [geminiKey, setGeminiKey] = useState("");
  const [saving, setSaving] = useState(false);
  const [savedToast, setSavedToast] = useState(false);
  const [previewError, setPreviewError] = useState("");
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const checkAndLoad = async () => {
    try {
      await api.health();
      setServerStatus("ok");
      const [s, p] = await Promise.all([api.getSettings(), api.presets()]);
      setSettings(s);
      if (p.voices.length > 0) setVoices(p.voices);
    } catch {
      setServerStatus("err");
    }
  };

  useEffect(() => {
    setServerUrl(getApiBase());
    checkAndLoad();
  }, []);

  const handleSaveServerUrl = async (e: React.FormEvent) => {
    e.preventDefault();
    const clean = setApiBase(serverUrl);
    setServerUrl(clean);
    await checkAndLoad();
  };

  const handlePlay = async (presetId: string) => {
    setPlayingId(presetId);
    setPreviewError("");
    try {
      const url = await api.previewVoice(presetId, sampleText);
      if (audioRef.current) audioRef.current.pause();
      const audio = new Audio(url);
      audioRef.current = audio;
      await audio.play();
    } catch (e: unknown) {
      setPreviewError(e instanceof Error ? e.message : "Ovozni tinglab bo‘lmadi");
    } finally {
      setPlayingId(null);
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!settings) return;
    setSaving(true);
    try {
      const res = await api.saveSettings({
        ...settings,
        gemini_api_key: geminiKey.trim(),
        elevenlabs_api_key: "",
      });
      setSettings(res);
      setGeminiKey("");
      setSavedToast(true);
      setTimeout(() => setSavedToast(false), 2500);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Zero-Key Banner */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-emerald-500/30 bg-emerald-500/10 p-5">
        <div className="flex items-start gap-3">
          <ShieldCheck className="mt-0.5 h-6 w-6 shrink-0 text-emerald-400" />
          <div>
            <h1 className="text-lg font-bold text-white">
              Dava Uzdaub — 100% API-kalitsiz Tayyor!
            </h1>
            <p className="mt-0.5 text-sm text-emerald-100/80">
              Hech qanday API kalit kiritmasdan 1–2 soatlik Xitoy, Ingliz, Rus va Koreys
              filmlarini 6 xil o‘zbekcha studiya ovozida dublyaj va istalgan tilda subtitr qila olasiz.
            </p>
          </div>
        </div>
      </div>

      {/* Backend Server Connection Card (essential for GitHub Pages + VPS) */}
      <form
        onSubmit={handleSaveServerUrl}
        className="rounded-2xl border border-slate-800 bg-[#0f131f]/90 p-5 sm:p-6"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Server className="h-5 w-5 text-sky-400" />
            <h2 className="text-base font-bold text-white">
              Backend Server Manzili (GitHub Pages / Lokal PC / VPS)
            </h2>
          </div>
          {serverStatus === "ok" && (
            <span className="flex items-center gap-1 rounded-full bg-emerald-500/15 px-3 py-1 text-xs font-semibold text-emerald-300">
              <CheckCircle2 className="h-3.5 w-3.5" />
              Server ulangan
            </span>
          )}
          {serverStatus === "err" && (
            <span className="flex items-center gap-1 rounded-full bg-amber-500/15 px-3 py-1 text-xs font-semibold text-amber-300">
              <XCircle className="h-3.5 w-3.5" />
              Server ulanmagan
            </span>
          )}
        </div>
        <p className="mt-1 text-xs text-slate-400">
          GitHub Pages’dan foydalanganda kompyuteringizda{" "}
          <code className="rounded bg-slate-950 px-1.5 py-0.5 font-mono text-amber-300">
            ./start.sh
          </code>{" "}
          ni yoqing (<code className="font-mono">http://127.0.0.1:8000</code>) yoki VPS serveringiz manzilini kiriting.
        </p>

        <div className="mt-3 flex flex-col gap-2 sm:flex-row">
          <input
            value={serverUrl}
            onChange={(e) => setServerUrl(e.target.value)}
            placeholder="http://127.0.0.1:8000 yoki https://api.dava-uzdaub.uz"
            className="flex-1 rounded-xl border border-slate-800 bg-slate-950 px-3.5 py-2.5 text-sm text-white outline-none focus:border-sky-400"
          />
          <button
            type="submit"
            className="rounded-xl bg-sky-400 px-5 py-2.5 text-xs font-bold text-slate-950 transition hover:brightness-105"
          >
            Ulash va Tekshirish
          </button>
        </div>
      </form>

      {/* 6 Uzbek Cinema & Anime Voice Audition Studio */}
      <section className="rounded-2xl border border-slate-800 bg-[#0f131f]/90 p-5 sm:p-6">
        <h2 className="text-base font-bold text-white">
          O‘zbekcha Studiya Ovozlari (6 ta Profil)
        </h2>
        <p className="mt-0.5 text-xs text-slate-400">
          O‘zingiz xohlagan o‘zbekcha jumlani yozing va har bir kino/anime ovozini tinglab ko‘ring
        </p>

        <textarea
          rows={2}
          value={sampleText}
          onChange={(e) => setSampleText(e.target.value)}
          className="mt-3 w-full rounded-xl border border-slate-800 bg-slate-950 px-3.5 py-2.5 text-sm text-white outline-none focus:border-amber-400"
        />

        {previewError && (
          <p className="mt-2 text-xs text-amber-300">{previewError}</p>
        )}

        <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {voices.map((v) => (
            <div
              key={v.id}
              className="flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-950/75 p-4"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-bold text-white">{v.name}</span>
                  <span className="rounded-full bg-slate-800 px-2 py-0.5 text-[10px] uppercase text-slate-300">
                    {v.gender === "male" ? "Erkak" : "Ayol"}
                  </span>
                </div>
                <p className="mt-1.5 text-xs text-slate-400">{v.description}</p>
              </div>

              <button
                type="button"
                onClick={() => handlePlay(v.id)}
                disabled={playingId !== null}
                className="mt-4 flex w-full items-center justify-center gap-2 rounded-lg border border-amber-400/40 bg-amber-400/10 py-2 text-xs font-semibold text-amber-200 transition hover:bg-amber-400/20 disabled:opacity-50"
              >
                {playingId === v.id ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Volume2 className="h-4 w-4" />
                )}
                <span>Ovozni tinglash</span>
              </button>
            </div>
          ))}
        </div>
      </section>

      {/* Defaults + Optional Pro Upgrade */}
      {settings && (
        <form
          onSubmit={handleSave}
          className="space-y-5 rounded-2xl border border-slate-800 bg-[#0f131f]/90 p-5 sm:p-6"
        >
          <h2 className="text-base font-bold text-white">
            1–2 Soatlik Filmlar Uchun Standart Sozlamalar
          </h2>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-400">
                Whisper CPU modeli (8GB RAM uchun)
              </label>
              <select
                value={settings.whisper_model}
                onChange={(e) =>
                  setSettings({ ...settings, whisper_model: e.target.value })
                }
                className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value="tiny">tiny (eng tez · 300MB RAM)</option>
                <option value="base">base (tavsiya · 500MB RAM)</option>
                <option value="small">small (aniqroq · 900MB RAM)</option>
              </select>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-400">
                Bo‘lak uzunligi (Chunking)
              </label>
              <select
                value={settings.chunk_duration_sec}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    chunk_duration_sec: Number(e.target.value),
                  })
                }
                className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value={300}>5 daqiqalik bo‘laklar</option>
                <option value={600}>10 daqiqalik bo‘laklar (Tavsiya)</option>
                <option value={900}>15 daqiqalik bo‘laklar</option>
              </select>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-400">
                Asosiy rejim
              </label>
              <select
                value={settings.engine_mode}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    engine_mode: e.target.value as "free" | "pro",
                  })
                }
                className="w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value="free">Bepul / 0-Kalit Rejim (Tavsiya)</option>
                <option value="pro">Pro Rejim (Gemini kaliti bo‘lsa)</option>
              </select>
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-200">
              <KeyRound className="h-4 w-4 text-violet-400" />
              <span>Ixtiyoriy: Gemini Pro Kengaytma (Majburiy emas)</span>
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Bo‘sh qoldirsangiz Dava Uzdaub bepul rejimda to‘liq ishlayveradi.
            </p>
            <input
              type="password"
              value={geminiKey}
              onChange={(e) => setGeminiKey(e.target.value)}
              placeholder={
                settings.has_gemini_key
                  ? `Saqlangan: ${settings.gemini_api_key_masked} (yangilash uchun kiriting)`
                  : "AIza... (ixtiyoriy)"
              }
              className="mt-2.5 w-full rounded-xl border border-slate-800 bg-slate-900 px-3.5 py-2 text-sm text-white outline-none focus:border-violet-400"
            />
          </div>

          <div className="flex items-center gap-3">
            <button
              type="submit"
              disabled={saving}
              className="flex items-center gap-2 rounded-xl bg-amber-400 px-5 py-2.5 text-sm font-bold text-slate-950 transition hover:brightness-105 disabled:opacity-50"
            >
              {saving ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Save className="h-4 w-4" />
              )}
              Sozlamalarni Saqlash
            </button>
            {savedToast && (
              <span className="flex items-center gap-1 text-xs font-medium text-emerald-400">
                <CheckCircle2 className="h-4 w-4" />
                Saqlandi!
              </span>
            )}
          </div>
        </form>
      )}
    </div>
  );
}
