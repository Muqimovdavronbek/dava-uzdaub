class VoicePreset {
  const VoicePreset({
    required this.id,
    required this.name,
    required this.gender,
    required this.description,
  });

  final String id;
  final String name;
  final String gender;
  final String description;

  factory VoicePreset.fromJson(Map<String, dynamic> json) {
    return VoicePreset(
      id: (json['id'] ?? '').toString(),
      name: (json['name'] ?? '').toString(),
      gender: (json['gender'] ?? 'male').toString(),
      description: (json['description'] ?? '').toString(),
    );
  }
}

class SubtitleStyleItem {
  const SubtitleStyleItem({
    required this.id,
    required this.name,
    required this.description,
  });

  final String id;
  final String name;
  final String description;

  factory SubtitleStyleItem.fromJson(Map<String, dynamic> json) {
    return SubtitleStyleItem(
      id: (json['id'] ?? 'cinema_gold').toString(),
      name: (json['name'] ?? '').toString(),
      description: (json['description'] ?? '').toString(),
    );
  }
}

class JobItem {
  const JobItem({
    required this.id,
    required this.title,
    required this.sourcePath,
    required this.sourceLanguage,
    required this.detectedLanguage,
    required this.taskType,
    required this.subtitleLangMode,
    required this.subtitleTargetLanguage,
    required this.subtitleStyle,
    required this.subtitleFontSize,
    required this.subtitlePosition,
    required this.subtitleMode,
    required this.dubMode,
    required this.outputFormat,
    required this.durationSec,
    required this.status,
    required this.stageMessage,
    required this.progress,
    required this.outputVideoPath,
    required this.outputSrtPath,
    required this.outputAssPath,
    required this.outputAudioPath,
    required this.errorMessage,
  });

  final String id;
  final String title;
  final String sourcePath;
  final String sourceLanguage;
  final String detectedLanguage;
  final String taskType;
  final String subtitleLangMode;
  final String subtitleTargetLanguage;
  final String subtitleStyle;
  final int subtitleFontSize;
  final String subtitlePosition;
  final String subtitleMode;
  final String dubMode;
  final String outputFormat;
  final double durationSec;
  final String status;
  final String stageMessage;
  final double progress;
  final String outputVideoPath;
  final String outputSrtPath;
  final String outputAssPath;
  final String outputAudioPath;
  final String errorMessage;

  bool get isSubtitleOnly => taskType == 'subtitle_only';
  bool get isWorking => !['completed', 'paused', 'failed'].contains(status);

  String get displayPair {
    final src = (detectedLanguage.isNotEmpty ? detectedLanguage : sourceLanguage)
        .toUpperCase();
    if (isSubtitleOnly) {
      if (subtitleLangMode == 'source_only') return '$src (Asl)';
      final tgt = subtitleTargetLanguage.toUpperCase();
      return subtitleLangMode == 'bilingual' ? '$src → $tgt+$src' : '$src → $tgt';
    }
    return '$src → UZ';
  }

  factory JobItem.fromJson(Map<String, dynamic> json) {
    return JobItem(
      id: (json['id'] ?? '').toString(),
      title: (json['title'] ?? 'Video').toString(),
      sourcePath: (json['source_path'] ?? '').toString(),
      sourceLanguage: (json['source_language'] ?? 'auto').toString(),
      detectedLanguage: (json['detected_language'] ?? '').toString(),
      taskType: (json['task_type'] ?? 'dubbing').toString(),
      subtitleLangMode: (json['subtitle_lang_mode'] ?? 'translated').toString(),
      subtitleTargetLanguage:
          (json['subtitle_target_language'] ?? 'uz').toString(),
      subtitleStyle: (json['subtitle_style'] ?? 'cinema_gold').toString(),
      subtitleFontSize: (json['subtitle_font_size'] as num?)?.toInt() ?? 52,
      subtitlePosition: (json['subtitle_position'] ?? 'bottom').toString(),
      subtitleMode: (json['subtitle_mode'] ?? 'soft').toString(),
      dubMode: (json['dub_mode'] ?? 'multi_speaker').toString(),
      outputFormat: (json['output_format'] ?? 'mkv').toString(),
      durationSec: (json['duration_sec'] as num?)?.toDouble() ?? 0.0,
      status: (json['status'] ?? 'queued').toString(),
      stageMessage: (json['stage_message'] ?? '').toString(),
      progress: (json['progress'] as num?)?.toDouble() ?? 0.0,
      outputVideoPath: (json['output_video_path'] ?? '').toString(),
      outputSrtPath: (json['output_srt_path'] ?? '').toString(),
      outputAssPath: (json['output_ass_path'] ?? '').toString(),
      outputAudioPath: (json['output_audio_path'] ?? '').toString(),
      errorMessage: (json['error_message'] ?? '').toString(),
    );
  }
}

class SegmentItem {
  const SegmentItem({
    required this.id,
    required this.startSec,
    required this.endSec,
    required this.speakerId,
    required this.sourceText,
    required this.uzbekText,
    required this.emotion,
  });

  final int id;
  final double startSec;
  final double endSec;
  final String speakerId;
  final String sourceText;
  final String uzbekText;
  final String emotion;

  factory SegmentItem.fromJson(Map<String, dynamic> json) {
    return SegmentItem(
      id: (json['id'] as num?)?.toInt() ?? 0,
      startSec: (json['start_sec'] as num?)?.toDouble() ?? 0.0,
      endSec: (json['end_sec'] as num?)?.toDouble() ?? 0.0,
      speakerId: (json['speaker_id'] ?? 'spk_0').toString(),
      sourceText: (json['source_text'] ?? '').toString(),
      uzbekText: (json['uzbek_text'] ?? '').toString(),
      emotion: (json['emotion'] ?? 'neutral').toString(),
    );
  }
}

String formatTimecode(double seconds) {
  final s = seconds < 0 ? 0 : seconds.floor();
  final h = s ~/ 3600;
  final m = (s % 3600) ~/ 60;
  final rem = s % 60;
  if (h > 0) {
    return '$h:${m.toString().padLeft(2, '0')}:${rem.toString().padLeft(2, '0')}';
  }
  return '${m.toString().padLeft(2, '0')}:${rem.toString().padLeft(2, '0')}';
}
