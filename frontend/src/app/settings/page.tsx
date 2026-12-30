"use client";

import { useEffect, useRef, useState } from "react";
import { CheckCircle2, KeyRound, Loader2, Save, ShieldCheck, Volume2 } from "lucide-react";
import { api } from "@/lib/api";
import type { StudioSettingsData, VoicePreset } from "@/lib/types";

export default function SettingsPage() {
  const [settings, setSettings] = useState<StudioSettingsData | null>(null);
  const [voices, setVoices] = useState<VoicePreset[]>([]);
  const [sampleText, setSampleText] = useState(
    "Salom! Men UzDub Studio professional o‘zbek dublyaj ovoziman. Kino va animelarni birga jonlantiramiz!"
  );
  const [playingId, setPlayingId] = useState<string | null>(null);
  const [geminiKey, setGeminiKey] = useState("");
  const [saving, setSaving] = useState(false);
  const [savedToast, setSavedToast] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    Promise.all([api.getSettings(), api.presets()]).then(([s, p]) => {
      setSettings(s);
      setVoices(p.voices);
    });
  }, []);

  const handlePlay = async (presetId: string) => {
    setPlayingId(presetId);
    try {
      const url = await api.previewVoice(presetId, sampleText);
      if (audioRef.current) audioRef.current.pause();
      const audio = new Audio(url);
      audioRef.current = audio;
      await audio.play();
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
              100% API-kalitsiz Tayyor Rejim Yoqilgan!
            </h1>
            <p className="mt-0.5 text-sm text-emerald-100/80">
              Hech qanday API kalit kiritmasdan 1–2 soatlik Xitoy, Ingliz, Rus va Koreys
              filmlarini 6 xil o‘zbekcha studiya ovozida dublyaj qilishingiz mumkin.
            </p>
          </div>
        </div>
      </div>

      {/* 6 Uzbek Cinema & Anime Voice Audition Studio */}
      <section className="rounded-2xl border border-slate-800 bg-[#0f131f]/90 p-5 sm:p-6">
        <h2 className="text-base font-bold text-white">
          O‘zbekcha Studiya Ovozlari (Jonli Sinov)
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

          {/* Strictly Optional Pro API Key */}
          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-200">
              <KeyRound className="h-4 w-4 text-violet-400" />
              <span>Ixtiyoriy: Gemini Pro Kengaytma (Majburiy emas)</span>
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Agar kelajakda yanada badiiy tarjima va Gemini 3.8 TTS xohlasangiz, bu yerga
              GEMINI_API_KEY qo‘shishingiz mumkin. Bo‘sh qoldirsangiz dastur bepul rejimda
              to‘liq ishlayveradi.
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
