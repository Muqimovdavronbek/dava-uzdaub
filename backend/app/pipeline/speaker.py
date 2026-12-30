from __future__ import annotations

import wave
from pathlib import Path
from typing import Any

import numpy as np

# Archetype speaker clusters mapped directly to our 6 Studio Voice Personas
SPEAKER_ARCHETYPES: dict[str, dict[str, Any]] = {
    "spk_baritone": {
        "label": "Katta / Vazmin Erkak",
        "gender": "male",
        "voice_preset": "cinema_baritone",
        "default_pitch": 105.0,
    },
    "spk_hero_male": {
        "label": "Bosh Qahramon (Erkak)",
        "gender": "male",
        "voice_preset": "hero_male",
        "default_pitch": 138.0,
    },
    "spk_youth_male": {
        "label": "Yosh Yigit / Anime",
        "gender": "male",
        "voice_preset": "anime_youth_male",
        "default_pitch": 172.0,
    },
    "spk_hero_female": {
        "label": "Bosh Qahramon (Ayol)",
        "gender": "female",
        "voice_preset": "hero_female",
        "default_pitch": 215.0,
    },
    "spk_anime_girl": {
        "label": "Qizaloq / Jonli Ayol",
        "gender": "female",
        "voice_preset": "anime_girl",
        "default_pitch": 265.0,
    },
    "spk_elder_female": {
        "label": "Vazmin Ayol / Hikoyachi",
        "gender": "female",
        "voice_preset": "warm_female",
        "default_pitch": 195.0,
    },
}


def estimate_pitch_and_energy(
    samples: np.ndarray, sample_rate: int = 16000
) -> tuple[float, float]:
    """
    Fast, CPU-only fundamental frequency (F0) & RMS energy estimator using
    windowed autocorrelation over voiced frames (75 Hz - 360 Hz).
    Works cleanly on 8GB RAM laptops with zero GPU and zero API keys.
    """
    if samples.size < int(sample_rate * 0.12):
        return 145.0, 0.05

    arr = samples.astype(np.float32) / 32768.0
    rms = float(np.sqrt(np.mean(arr ** 2) + 1e-12))

    # Analyze up to 25 frames of 40ms across the segment
    frame_len = int(sample_rate * 0.04)
    hop = max(frame_len, len(arr) // 25)
    min_lag = int(sample_rate / 360.0)
    max_lag = int(sample_rate / 75.0)
    if max_lag >= frame_len:
        max_lag = frame_len - 1

    f0_values: list[float] = []
    window = np.hanning(frame_len).astype(np.float32)

    for start in range(0, len(arr) - frame_len, hop):
        frame = arr[start : start + frame_len]
        frame_rms = float(np.sqrt(np.mean(frame ** 2)))
        if frame_rms < 0.015:
            continue
        frame = (frame - np.mean(frame)) * window
        corr = np.correlate(frame, frame, mode="full")[frame_len - 1 :]
        if corr[0] <= 1e-8:
            continue
        corr = corr / corr[0]
        segment_corr = corr[min_lag:max_lag]
        if segment_corr.size == 0:
            continue
        peak_idx = int(np.argmax(segment_corr))
        peak_val = float(segment_corr[peak_idx])
        if peak_val >= 0.32:
            lag = min_lag + peak_idx
            f0 = sample_rate / float(lag)
            if 75.0 <= f0 <= 360.0:
                f0_values.append(f0)

    if not f0_values:
        return 145.0, rms
    return float(np.median(f0_values)), rms


def _pitch_to_archetype(f0: float) -> str:
    if f0 < 120.0:
        return "spk_baritone"
    if f0 < 158.0:
        return "spk_hero_male"
    if f0 < 185.0:
        return "spk_youth_male"
    if f0 < 235.0:
        return "spk_hero_female"
    return "spk_anime_girl"


def classify_speakers_for_segments(
    asr_wav_path: Path,
    segments: list[dict[str, Any]],
    dub_mode: str = "multi_speaker",
    narrator_preset: str = "cinema_baritone",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Assigns speaker IDs, emotion hints, and builds the job's Speaker Cast table.
    - In 'single_narrator' mode: maps all lines to a single charismatic studio narrator.
    - In 'multi_speaker' mode: reads each dialogue segment's audio slice from 16kHz WAV,
      classifies speaker voice pitch/gender/energy, and assigns distinct studio personas.
    """
    if dub_mode == "single_narrator":
        for seg in segments:
            seg["speaker_id"] = "narrator"
            seg["emotion"] = seg.get("emotion") or "neutral"
        speakers = [
            {
                "speaker_id": "narrator",
                "label": "Bosh Diktor (Kino/Anime Studiya)",
                "gender": "female" if "female" in narrator_preset or "girl" in narrator_preset else "male",
                "avg_pitch_hz": 125.0,
                "voice_preset": narrator_preset,
                "line_count": len(segments),
            }
        ]
        return segments, speakers

    # Multi-speaker acoustic analysis directly via wave random-access seeking (tiny RAM!)
    speaker_stats: dict[str, list[float]] = {}
    energies: list[float] = []

    if asr_wav_path.exists():
        with wave.open(str(asr_wav_path), "rb") as wf:
            sr = wf.getframerate()
            n_frames = wf.getnframes()

            seg_pitches: list[tuple[float, float]] = []
            for seg in segments:
                s_frame = max(0, int(float(seg["start_sec"]) * sr))
                e_frame = min(n_frames, int(float(seg["end_sec"]) * sr))
                # Cap read to 4 seconds per segment for speed
                count = min(e_frame - s_frame, sr * 4)
                if count <= 0:
                    f0, rms = 145.0, 0.05
                else:
                    wf.setpos(s_frame)
                    raw = wf.readframes(count)
                    samples = np.frombuffer(raw, dtype=np.int16)
                    f0, rms = estimate_pitch_and_energy(samples, sr)
                seg_pitches.append((f0, rms))
                energies.append(rms)

        median_energy = float(np.median(energies)) if energies else 0.05

        for seg, (f0, rms) in zip(segments, seg_pitches):
            # If Pro ASR already gave distinct spk_0/spk_1 labels, preserve them while enriching pitch
            existing_spk = seg.get("speaker_id", "spk_0")
            if existing_spk.startswith("spk_") and existing_spk not in ("spk_0", ""):
                spk_key = existing_spk
            else:
                spk_key = _pitch_to_archetype(f0)
            seg["speaker_id"] = spk_key
            speaker_stats.setdefault(spk_key, []).append(f0)

            # Simple acoustic emotion hint
            if rms > median_energy * 1.75:
                seg["emotion"] = "excited"
            elif rms < median_energy * 0.45:
                seg["emotion"] = "whisper"
            else:
                seg["emotion"] = seg.get("emotion") or "neutral"
    else:
        for seg in segments:
            seg["speaker_id"] = "spk_hero_male"
            speaker_stats.setdefault("spk_hero_male", []).append(140.0)

    speakers: list[dict[str, Any]] = []
    for spk_key, pitches in sorted(speaker_stats.items(), key=lambda kv: -len(kv[1])):
        avg_f0 = round(float(np.median(pitches)), 1)
        if spk_key in SPEAKER_ARCHETYPES:
            meta = SPEAKER_ARCHETYPES[spk_key]
            speakers.append(
                {
                    "speaker_id": spk_key,
                    "label": meta["label"],
                    "gender": meta["gender"],
                    "avg_pitch_hz": avg_f0,
                    "voice_preset": meta["voice_preset"],
                    "line_count": len(pitches),
                }
            )
        else:
            arch_key = _pitch_to_archetype(avg_f0)
            meta = SPEAKER_ARCHETYPES[arch_key]
            speakers.append(
                {
                    "speaker_id": spk_key,
                    "label": f"{meta['label']} ({spk_key})",
                    "gender": meta["gender"],
                    "avg_pitch_hz": avg_f0,
                    "voice_preset": meta["voice_preset"],
                    "line_count": len(pitches),
                }
            )

    if not speakers:
        speakers.append(
            {
                "speaker_id": "spk_hero_male",
                "label": "Bosh Qahramon (Erkak)",
                "gender": "male",
                "avg_pitch_hz": 140.0,
                "voice_preset": narrator_preset,
                "line_count": len(segments),
            }
        )

    return segments, speakers
