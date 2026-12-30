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

const API_BASE = "";

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${url}`, {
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
    const res = await fetch("/api/voices/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        preset_id,
        text:
          text ||
          "Salom! Men UzDub Studio kino va anime dublyaj ovoziman. Yangi sarguzasht boshlanmoqda!",
        engine_mode: "free",
      }),
    });
    if (!res.ok) throw new Error("Ovoz namunasini yuklab bo‘lmadi");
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
    const res = await fetch(`/api/jobs/${jobId}/segments/${segId}/preview`, {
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
  if (typeof window === "undefined") return `ws://127.0.0.1:8000/ws/jobs/${jobId}`;
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.hostname}:8000/ws/jobs/${jobId}`;
}
