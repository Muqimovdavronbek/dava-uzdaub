"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowUp, Film, Folder, HardDrive, X } from "lucide-react";
import { api } from "@/lib/api";
import type { LocalBrowseResponse } from "@/lib/types";

interface Props {
  open: boolean;
  onClose: () => void;
  onSelect: (path: string, filename: string) => void;
}

export function LocalFileModal({ open, onClose, onSelect }: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [data, setData] = useState<LocalBrowseResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [customPath, setCustomPath] = useState("");
  const [error, setError] = useState("");

  const loadDir = async (dir?: string) => {
    setLoading(true);
    setError("");
    try {
      const res = await api.browseLocal(dir);
      setData(res);
      setCustomPath(res.current_dir);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Papkani ochib bo‘lmadi");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const dlg = dialogRef.current;
    if (!dlg) return;
    if (open) {
      if (!dlg.open) dlg.showModal();
      loadDir();
    } else if (dlg.open) {
      dlg.close();
    }
  }, [open]);

  return (
    <dialog
      ref={dialogRef}
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      className="m-auto w-[94vw] max-w-2xl rounded-2xl border border-slate-700/80 bg-[#0f131f] p-0 text-slate-100 shadow-2xl"
    >
      <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
        <div className="flex items-center gap-2.5">
          <HardDrive className="h-5 w-5 text-amber-400" />
          <div>
            <h3 className="text-base font-semibold text-white">
              Kompyuterdan video tanlash
            </h3>
            <p className="text-xs text-slate-400">
              1–2 soatlik katta MKV/MP4 fayllar nusxalanmasdan to‘g‘ridan-to‘g‘ri ochiladi
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="space-y-3 p-5">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            loadDir(customPath);
          }}
          className="flex gap-2"
        >
          <button
            type="button"
            onClick={() => data && loadDir(data.parent_dir)}
            className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs font-medium text-slate-300 hover:bg-slate-800"
          >
            <ArrowUp className="h-3.5 w-3.5" />
            Yuqoriga
          </button>
          <input
            value={customPath}
            onChange={(e) => setCustomPath(e.target.value)}
            placeholder="/home/admin3011/Videos"
            className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 outline-none focus:border-amber-400"
          />
          <button
            type="submit"
            className="rounded-lg bg-slate-800 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-700"
          >
            Ochish
          </button>
        </form>

        {error && (
          <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
            {error}
          </div>
        )}

        <div className="max-h-80 overflow-y-auto rounded-xl border border-slate-800 bg-slate-950/70 p-2">
          {loading ? (
            <div className="py-10 text-center text-sm text-slate-400">
              Yuklanmoqda...
            </div>
          ) : (
            <div className="space-y-1">
              {data?.directories.map((d) => (
                <button
                  key={d.path}
                  type="button"
                  onClick={() => loadDir(d.path)}
                  className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm text-slate-300 transition hover:bg-slate-800/80 hover:text-white"
                >
                  <Folder className="h-4 w-4 shrink-0 text-amber-400/80" />
                  <span className="truncate">{d.name}</span>
                </button>
              ))}

              {data?.videos.map((v) => (
                <button
                  key={v.path}
                  type="button"
                  onClick={() => {
                    onSelect(v.path, v.name);
                    onClose();
                  }}
                  className="flex w-full items-center justify-between gap-3 rounded-lg border border-transparent px-3 py-2.5 text-left text-sm transition hover:border-amber-400/40 hover:bg-amber-400/10"
                >
                  <div className="flex min-w-0 items-center gap-2.5">
                    <Film className="h-4 w-4 shrink-0 text-violet-400" />
                    <span className="truncate font-medium text-white">{v.name}</span>
                  </div>
                  <span className="shrink-0 rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-300">
                    {v.size_mb >= 1024
                      ? `${(v.size_mb / 1024).toFixed(2)} GB`
                      : `${v.size_mb} MB`}
                  </span>
                </button>
              ))}

              {data && data.directories.length === 0 && data.videos.length === 0 && (
                <div className="py-10 text-center text-sm text-slate-500">
                  Bu papkada video fayllar topilmadi (.mp4, .mkv, .avi, .mov, .webm)
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </dialog>
  );
}
