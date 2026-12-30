import 'dart:io';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../../../../ui/core/theme.dart';
import '../view_models/studio_view_model.dart';
import 'job_detail_screen.dart';

class SubtitlesScreen extends StatefulWidget {
  const SubtitlesScreen({super.key, required this.viewModel});

  final StudioViewModel viewModel;

  @override
  State<SubtitlesScreen> createState() => _SubtitlesScreenState();
}

class _SubtitlesScreenState extends State<SubtitlesScreen> {
  final _pathCtrl = TextEditingController();
  final _titleCtrl = TextEditingController();
  final _picker = ImagePicker();

  String _sourceLang = 'zh';
  String _targetLang = 'uz';
  String _langMode = 'translated';
  String _style = 'cinema_gold';
  int _fontSize = 52;
  String _position = 'bottom';
  String _exportMode = 'files_only';
  String _outFormat = 'mkv';
  bool _submitting = false;

  static const _srcLangs = [
    ('auto', 'Avto'),
    ('zh', 'Xitoy'),
    ('en', 'Ingliz'),
    ('ru', 'Rus'),
    ('ko', 'Koreys'),
  ];

  static const _tgtLangs = [
    ('uz', 'O‘zbekcha', 'Buyuk sarguzasht aynan shu kecha boshlanadi!'),
    ('en', 'Inglizcha', 'The great adventure begins right tonight!'),
    ('ru', 'Ruscha', 'Великое приключение начинается сегодня вечером!'),
    ('ko', 'Koreyscha', '위대한 모험이 바로 오늘 밤 시작됩니다!'),
    ('zh', 'Xitoycha', '伟大的冒险就在今晚开始！'),
  ];

  static const _quickPairs = [
    ('Xitoy → O‘zbek', 'zh', 'uz'),
    ('Xitoy → Ingliz', 'zh', 'en'),
    ('Ingliz → O‘zbek', 'en', 'uz'),
    ('Koreys → O‘zbek', 'ko', 'uz'),
    ('Koreys → Ingliz', 'ko', 'en'),
    ('Rus → O‘zbek', 'ru', 'uz'),
  ];

  Future<void> _pickAndUpload() async {
    final picked = await _picker.pickVideo(source: ImageSource.gallery);
    if (picked == null) return;
    final uploaded = await widget.viewModel.uploadVideo(File(picked.path));
    if (uploaded != null && mounted) {
      setState(() {
        _pathCtrl.text = uploaded;
        if (_titleCtrl.text.isEmpty) {
          _titleCtrl.text = picked.name.replaceAll(RegExp(r'\.[^.]+$'), '');
        }
      });
    }
  }

  Future<void> _submit() async {
    if (_pathCtrl.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Avval videoni tanlang yoki fayl yo‘lini kiriting')),
      );
      return;
    }
    setState(() => _submitting = true);
    final job = await widget.viewModel.startSubtitles({
      'title': _titleCtrl.text.trim().isEmpty ? null : _titleCtrl.text.trim(),
      'source_path': _pathCtrl.text.trim(),
      'source_language': _sourceLang,
      'subtitle_target_language': _targetLang,
      'subtitle_lang_mode': _langMode,
      'subtitle_style': _style,
      'subtitle_font_size': _fontSize,
      'subtitle_position': _position,
      'subtitle_mode': _exportMode,
      'output_format': _outFormat,
      'engine_mode': 'free',
      'whisper_model': 'base',
    });
    if (mounted) {
      setState(() => _submitting = false);
      if (job != null) {
        _pathCtrl.clear();
        _titleCtrl.clear();
        Navigator.of(context).push(
          MaterialPageRoute(
            builder: (_) => JobDetailScreen(
              jobId: job.id,
              viewModel: widget.viewModel,
            ),
          ),
        );
      }
    }
  }

  @override
  void dispose() {
    _pathCtrl.dispose();
    _titleCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final sampleTarget = _tgtLangs
        .firstWhere((e) => e.$1 == _targetLang, orElse: () => _tgtLangs.first)
        .$3;
    final previewFont = _fontSize <= 44 ? 12.0 : (_fontSize >= 60 ? 16.0 : 14.0);

    return ListenableBuilder(
      listenable: widget.viewModel,
      builder: (context, _) {
        final vm = widget.viewModel;
        return ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      '1. Subtitri Yo‘q Video Tanlash',
                      style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                    ),
                    const SizedBox(height: 10),
                    SizedBox(
                      width: double.infinity,
                      child: FilledButton.tonalIcon(
                        onPressed: vm.isUploading ? null : _pickAndUpload,
                        icon: const Icon(Icons.upload_file_rounded),
                        label: Text(
                          vm.isUploading
                              ? 'Yuklanmoqda...'
                              : 'Telefondan Video Yuklash',
                        ),
                      ),
                    ),
                    const SizedBox(height: 10),
                    TextField(
                      controller: _pathCtrl,
                      decoration: const InputDecoration(
                        labelText: 'Yoki serverdagi fayl yo‘li',
                        hintText: '/home/admin3011/Videos/donghua.mp4',
                      ),
                    ),
                    const SizedBox(height: 10),
                    TextField(
                      controller: _titleCtrl,
                      decoration: const InputDecoration(
                        labelText: 'Loyiha nomi (ixtiyoriy)',
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      '2. Tillarni Sozlash (Asl Til → Subtitr Tili)',
                      style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                    ),
                    const SizedBox(height: 8),
                    Wrap(
                      spacing: 6,
                      runSpacing: 6,
                      children: _quickPairs.map((p) {
                        final active = _sourceLang == p.$2 &&
                            _targetLang == p.$3 &&
                            _langMode != 'source_only';
                        return ActionChip(
                          label: Text(p.$1, style: const TextStyle(fontSize: 11)),
                          backgroundColor: active
                              ? UzDubTheme.skyAccent.withValues(alpha: 0.25)
                              : null,
                          onPressed: () => setState(() {
                            _sourceLang = p.$2;
                            _targetLang = p.$3;
                            if (_langMode == 'source_only') _langMode = 'translated';
                          }),
                        );
                      }).toList(),
                    ),
                    const SizedBox(height: 12),
                    const Text('Kino / Anime asl tili:', style: TextStyle(fontSize: 12, color: Colors.white70)),
                    const SizedBox(height: 6),
                    Wrap(
                      spacing: 6,
                      children: _srcLangs.map((l) {
                        return ChoiceChip(
                          label: Text(l.$2),
                          selected: _sourceLang == l.$1,
                          onSelected: (_) => setState(() => _sourceLang = l.$1),
                        );
                      }).toList(),
                    ),
                    if (_langMode != 'source_only') ...[
                      const SizedBox(height: 12),
                      const Text('Subtitr chiqadigan til:', style: TextStyle(fontSize: 12, color: Colors.white70)),
                      const SizedBox(height: 6),
                      Wrap(
                        spacing: 6,
                        children: _tgtLangs.map((l) {
                          return ChoiceChip(
                            label: Text(l.$2),
                            selected: _targetLang == l.$1,
                            selectedColor: UzDubTheme.cinemaGold.withValues(alpha: 0.25),
                            onSelected: (_) => setState(() => _targetLang = l.$1),
                          );
                        }).toList(),
                      ),
                    ],
                    const SizedBox(height: 12),
                    DropdownButtonFormField<String>(
                      initialValue: _langMode,
                      decoration: const InputDecoration(labelText: 'Subtitr Ko‘rinish Rejimi'),
                      items: const [
                        DropdownMenuItem(value: 'translated', child: Text('Faqat tanlangan tilda')),
                        DropdownMenuItem(value: 'bilingual', child: Text('Ikki tilli (Tarjima + Asl til)')),
                        DropdownMenuItem(value: 'source_only', child: Text('Faqat asl tilda (tarjimasiz)')),
                      ],
                      onChanged: (v) {
                        if (v != null) setState(() => _langMode = v);
                      },
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      '3. Subtitr Dizayni va Joylashuvi (16:9 Namuna)',
                      style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                    ),
                    const SizedBox(height: 10),
                    Container(
                      height: 105,
                      width: double.infinity,
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: const Color(0xFF060A13),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: Colors.white12),
                      ),
                      child: Column(
                        mainAxisAlignment: _position == 'top'
                            ? MainAxisAlignment.start
                            : MainAxisAlignment.end,
                        children: [
                          Container(
                            padding: _style == 'netflix_white'
                                ? const EdgeInsets.symmetric(horizontal: 10, vertical: 4)
                                : EdgeInsets.zero,
                            decoration: _style == 'netflix_white'
                                ? BoxDecoration(
                                    color: Colors.black.withValues(alpha: 0.78),
                                    borderRadius: BorderRadius.circular(6),
                                  )
                                : null,
                            child: Text(
                              _langMode == 'source_only'
                                  ? '你好，英雄们，我们的冒险现在开始！'
                                  : sampleTarget,
                              textAlign: TextAlign.center,
                              style: TextStyle(
                                fontSize: previewFont,
                                fontWeight: FontWeight.w700,
                                color: _style == 'cinema_gold'
                                    ? const Color(0xFFF8D86B)
                                    : Colors.white,
                              ),
                            ),
                          ),
                          if (_langMode == 'bilingual')
                            const Padding(
                              padding: EdgeInsets.only(top: 3),
                              child: Text(
                                '你好，英雄们，我们的冒险现在开始！',
                                textAlign: TextAlign.center,
                                style: TextStyle(fontSize: 11, color: Colors.white70),
                              ),
                            ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        Expanded(
                          child: DropdownButtonFormField<String>(
                            initialValue: _style,
                            decoration: const InputDecoration(labelText: 'Dizayn'),
                            items: vm.subtitleStyles
                                .map((s) => DropdownMenuItem(value: s.id, child: Text(s.name)))
                                .toList(),
                            onChanged: (v) {
                              if (v != null) setState(() => _style = v);
                            },
                          ),
                        ),
                        const SizedBox(width: 10),
                        SizedBox(
                          width: 120,
                          child: DropdownButtonFormField<int>(
                            initialValue: _fontSize,
                            decoration: const InputDecoration(labelText: 'Shrift'),
                            items: const [
                              DropdownMenuItem(value: 42, child: Text('42px')),
                              DropdownMenuItem(value: 52, child: Text('52px')),
                              DropdownMenuItem(value: 64, child: Text('64px')),
                            ],
                            onChanged: (v) {
                              if (v != null) setState(() => _fontSize = v);
                            },
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    Row(
                      children: [
                        Expanded(
                          child: DropdownButtonFormField<String>(
                            initialValue: _position,
                            decoration: const InputDecoration(labelText: 'Joylashuvi'),
                            items: const [
                              DropdownMenuItem(value: 'bottom', child: Text('Pastda')),
                              DropdownMenuItem(value: 'top', child: Text('Tepada')),
                            ],
                            onChanged: (v) {
                              if (v != null) setState(() => _position = v);
                            },
                          ),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: DropdownButtonFormField<String>(
                            initialValue: _exportMode,
                            decoration: const InputDecoration(labelText: 'Eksport'),
                            items: const [
                              DropdownMenuItem(value: 'files_only', child: Text('Faqat SRT+ASS')),
                              DropdownMenuItem(value: 'soft', child: Text('Video + Softsub')),
                              DropdownMenuItem(value: 'hard', child: Text('Video Hardsub')),
                            ],
                            onChanged: (v) {
                              if (v != null) setState(() => _exportMode = v);
                            },
                          ),
                        ),
                      ],
                    ),
                    if (_exportMode != 'files_only') ...[
                      const SizedBox(height: 10),
                      DropdownButtonFormField<String>(
                        initialValue: _outFormat,
                        decoration: const InputDecoration(labelText: 'Video Formati'),
                        items: const [
                          DropdownMenuItem(value: 'mkv', child: Text('MKV (ASS + asl sifat)')),
                          DropdownMenuItem(value: 'mp4', child: Text('MP4')),
                        ],
                        onChanged: (v) {
                          if (v != null) setState(() => _outFormat = v);
                        },
                      ),
                    ],
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),
            SizedBox(
              height: 52,
              child: FilledButton.icon(
                style: FilledButton.styleFrom(
                  backgroundColor: UzDubTheme.skyAccent,
                  foregroundColor: Colors.black,
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                ),
                onPressed: (_submitting || vm.isUploading) ? null : _submit,
                icon: _submitting
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(strokeWidth: 2, color: Colors.black),
                      )
                    : const Icon(Icons.subtitles_rounded),
                label: Text(
                  'Subtitr Yaratish (${_sourceLang.toUpperCase()} → ${_langMode == 'source_only' ? _sourceLang.toUpperCase() : _targetLang.toUpperCase()})',
                  style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15),
                ),
              ),
            ),
          ],
        );
      },
    );
  }
}
