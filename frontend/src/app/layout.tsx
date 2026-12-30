import type { Metadata } from "next";
import Link from "next/link";
import { Clapperboard, Settings, Smartphone, Sparkles, Subtitles } from "lucide-react";
import "./globals.css";

export const metadata: Metadata = {
  title: "Dava Uzdaub — Kino va Anime Dublyaj & Subtitr Platformasi",
  description:
    "Xitoy, Ingliz, Rus va Koreys tilidagi 1–2 soatlik film hamda animelarni o‘zbek tiliga chiroyli ovoz va ko‘p tilli 16:9 subtitr bilan tayyorlovchi Dava Uzdaub studiyasi.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="uz" className="dark">
      <body className="studio-grid-bg antialiased selection:bg-amber-400/30 selection:text-amber-100">
        <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-[#07090f]/85 backdrop-blur-md">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3.5 sm:px-6">
            <Link href="/" className="group flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-amber-400 to-orange-500 text-slate-950 shadow-lg shadow-amber-500/20 transition-transform group-hover:scale-105">
                <Clapperboard className="h-5 w-5 stroke-[2.2]" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-lg font-bold tracking-tight text-white">
                    Dava Uzdaub
                  </span>
                  <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] font-medium text-emerald-300">
                    0-Kalit Tayyor
                  </span>
                </div>
                <p className="text-xs text-slate-400">
                  ZH · EN · RU · KO → O‘zbekcha Dublyaj &amp; 16:9 Subtitr
                </p>
              </div>
            </Link>

            <nav className="flex flex-wrap items-center gap-2">
              <Link
                href="/"
                className="flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium text-slate-300 transition hover:bg-slate-800/80 hover:text-white"
              >
                <Sparkles className="h-4 w-4 text-amber-400" />
                <span>Dublyaj</span>
              </Link>
              <Link
                href="/subtitles"
                className="flex items-center gap-1.5 rounded-lg border border-sky-500/30 bg-sky-500/10 px-3 py-2 text-sm font-medium text-sky-200 transition hover:bg-sky-500/20 hover:text-white"
              >
                <Subtitles className="h-4 w-4 text-sky-400" />
                <span>Subtitr Yaratish</span>
              </Link>
              <Link
                href="/settings"
                className="flex items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-2 text-sm font-medium text-slate-300 transition hover:border-slate-700 hover:text-white"
              >
                <Settings className="h-4 w-4 text-violet-400" />
                <span>Ovozlar &amp; Server</span>
              </Link>
              <a
                href="https://github.com/Muqimovdavronbek/dava-uzdaub/releases/latest"
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-1.5 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 text-sm font-semibold text-emerald-300 transition hover:bg-emerald-500/20"
              >
                <Smartphone className="h-4 w-4" />
                <span>Android APK</span>
              </a>
            </nav>
          </div>
        </header>

        <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">{children}</main>
      </body>
    </html>
  );
}
