import type {
  GlossaryEntry,
  JobRecord,
  LocalBrowseResponse,
  SegmentItem,
  SpeakerProfile,
  StudioSettingsData,
  SubtitleStyleOption,
  VoicePreset,
} from "./types";

const STORAGE_KEY = "dava_uzdaub_backend_url";

export const DEFAULT_VOICES: VoicePreset[] = [
  {
    id: "cinema_baritone",
    name: "Kino Diktor (Chuqur Bariton)",
    gender: "male",
    description: "Klassik o‘zbek kino-dublyaj diktori — iliq, vazmin va o‘ziga xos chiroyli ovoz",
    edge_voice: "uz-UZ-SardorNeural",
  },
  {
    id: "hero_male",
    name: "Bosh Qahramon (Erkak)",
    gender: "male",
    description: "Tiniq, ishonchli va energetik bosh qahramon ovozi",
    edge_voice: "uz-UZ-SardorNeural",
  },
  {
    id: "anime_youth_male",
    name: "Yosh Yigit / Anime Qahramon",
    gender: "male",
    description: "Jonli, yosh va dinamik anime bosh qahramoni tembri",
    edge_voice: "uz-UZ-SardorNeural",
  },
  {
    id: "hero_female",
    name: "Bosh Qahramon (Ayol)",
    gender: "female",
    description: "Mayin, tabiiy va ifodali ayol qahramon ovozi",
    edge_voice: "uz-UZ-MadinaNeural",
  },
  {
    id: "anime_girl",
    name: "Qizaloq / Jonli Anime Ayol",
    gender: "female",
    description: "Yorqin, tiniq va quvnoq anime qahramon qiz ovozi",
    edge_voice: "uz-UZ-MadinaNeural",
  },
  {
    id: "warm_female",
    name: "Vazmin Ayol / Hikoyachi",
    gender: "female",
    description: "Iliq, bosiq va chuqur hikoyachi ayol ovozi",
    edge_voice: "uz-UZ-MadinaNeural",
  },
];

export const DEFAULT_SUBTITLE_STYLES: SubtitleStyleOption[] = [
  {
    id: "cinema_gold",
    name: "Kino Oltin (Cinema Gold)",
    description: "Klassik kinoteatr uslubi — iliq oltin harflar, tiniq qora kontur va yumshoq soya",
  },
  {
    id: "anime_clean",
    name: "Anime Studiya (Fansub Clean)",
    description: "Yorqin oq harflar, to‘q ko‘k-qora qalin kontur — anime uchun ideal o‘qilishi",
  },
  {
    id: "netflix_white",
    name: "Streaming Quti (Netflix Box)",
    description: "Yarim shaffof qora fon ichida tiniq oq yozuv — yorqin kadrlarda ham mukammal ko‘rinadi",
  },
];

export function isGithubPagesHost(): boolean {
  if (typeof window === "undefined") return false;
  return window.location.hostname.endsWith("github.io");
}

export function getApiBase(): string {
  if (typeof window === "undefined") return "";
  const saved = window.localStorage.getItem(STORAGE_KEY)?.trim() || "";
  if (saved) return saved.replace(/\/+$/, "");
  if (isGithubPagesHost()) return "http://127.0.0.1:8000";
  return "";
}

export function setApiBase(url: string): string {
  const clean = url.trim().replace(/\/+$/, "");
  if (typeof window !== "undefined") {
    if (clean) {
      window.localStorage.setItem(STORAGE_KEY, clean);
    } else {
      window.localStorage.removeItem(STORAGE_KEY);
    }
  }
  return getApiBase();
}

export function getDownloadUrl(jobId: string, kind: string): string {
  return `${getApiBase()}/api/jobs/${jobId}/download/${kind}`;
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const fullUrl = `${getApiBase()}${url}`;
  const res = await fetch(fullUrl, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    let msg = `Server xatosi (${res.status})`;
    try {
      const data = await res.json();
      msg = data.detail || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () =>
    request<{
      status: string;
      ffmpeg_installed: boolean;
      zero_key_ready: boolean;
      pro_gemini_ready: boolean;
      supported_languages: { code: string; label: string }[];
    }>("/api/health"),

  presets: () =>
    request<{ voices: VoicePreset[]; subtitle_styles: SubtitleStyleOption[] }>(
      "/api/voices/presets"
    ),

  previewVoice: async (preset_id: string, text?: string): Promise<string> => {
    const res = await fetch(`${getApiBase()}/api/voices/preview`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        preset_id,
        text:
          text ||
          "Salom! Men Dava Uzdaub kino va anime dublyaj ovoziman. Yangi sarguzasht boshlanmoqda!",
        engine_mode: "free",
      }),
    });
    if (!res.ok) throw new Error("Ovoz namunasini yuklab bo‘lmadi (Backend ishga tushganini tekshiring)");
    const blob = await res.blob();
    return URL.createObjectURL(blob);
  },

  browseLocal: (directory?: string) => {
    const q = directory ? `?directory=${encodeURIComponent(directory)}` : "";
    return request<LocalBrowseResponse>(`/api/jobs/browse-local${q}`);
  },

  uploadVideo: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<{ filename: string; source_path: string; size_mb: number }>(
      "/api/jobs/upload",
      { method: "POST", body: fd }
    );
  },

  listJobs: () => request<JobRecord[]>("/api/jobs"),

  createJob: (payload: Record<string, unknown>) =>
    request<JobRecord>("/api/jobs", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  createSubtitleJob: (payload: Record<string, unknown>) =>
    request<JobRecord>("/api/jobs/subtitle", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateSubtitleSettings: (id: string, payload: Record<string, unknown>) =>
    request<JobRecord>(`/api/jobs/${id}/subtitle-settings`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  upgradeToDubbing: (id: string, payload: Record<string, unknown>) =>
    request<JobRecord>(`/api/jobs/${id}/upgrade-to-dubbing`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getJob: (id: string) => request<JobRecord>(`/api/jobs/${id}`),

  getSegments: (id: string) => request<SegmentItem[]>(`/api/jobs/${id}/segments`),

  updateSegment: (jobId: string, segId: number, payload: Record<string, unknown>) =>
    request<SegmentItem>(`/api/jobs/${jobId}/segments/${segId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  previewSegment: async (jobId: string, segId: number): Promise<string> => {
    const res = await fetch(`${getApiBase()}/api/jobs/${jobId}/segments/${segId}/preview`, {
      method: "POST",
    });
    if (!res.ok) throw new Error("Segment ovozini yaratib bo‘lmadi");
    const blob = await res.blob();
    return URL.createObjectURL(blob);
  },

  updateSpeaker: (jobId: string, speakerId: string, payload: Record<string, unknown>) =>
    request<SpeakerProfile>(`/api/jobs/${jobId}/speakers/${speakerId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  updateGlossary: (jobId: string, items: GlossaryEntry[]) =>
    request<GlossaryEntry[]>(`/api/jobs/${jobId}/glossary`, {
      method: "PUT",
      body: JSON.stringify(items),
    }),

  pauseJob: (id: string) => request(`/api/jobs/${id}/pause`, { method: "POST" }),
  resumeJob: (id: string) => request(`/api/jobs/${id}/resume`, { method: "POST" }),
  rerenderJob: (id: string) => request(`/api/jobs/${id}/rerender`, { method: "POST" }),
  deleteJob: (id: string) => request(`/api/jobs/${id}`, { method: "DELETE" }),

  getSettings: () => request<StudioSettingsData>("/api/settings"),
  saveSettings: (payload: Record<string, unknown>) =>
    request<StudioSettingsData>("/api/settings", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
};

export function formatTimecode(sec: number): string {
  const s = Math.max(0, Math.floor(sec));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const rem = s % 60;
  if (h > 0) {
    return `${h}:${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
  }
  return `${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
}

export function getWsUrl(jobId: string): string {
  const base = getApiBase();
  if (base) {
    const wsBase = base.replace(/^https:\/\//i, "wss://").replace(/^http:\/\//i, "ws://");
    return `${wsBase}/ws/jobs/${jobId}`;
  }
  if (typeof window === "undefined") return `ws://127.0.0.1:8000/ws/jobs/${jobId}`;
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.hostname}:8000/ws/jobs/${jobId}`;
}
