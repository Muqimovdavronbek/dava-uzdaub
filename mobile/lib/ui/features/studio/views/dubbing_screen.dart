import 'dart:io';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../../../../ui/core/theme.dart';
import '../view_models/studio_view_model.dart';
import 'job_detail_screen.dart';

class DubbingScreen extends StatefulWidget {
  const DubbingScreen({super.key, required this.viewModel});

  final StudioViewModel viewModel;

  @override
  State<DubbingScreen> createState() => _DubbingScreenState();
}

class _DubbingScreenState extends State<DubbingScreen> {
  final _pathCtrl = TextEditingController();
  final _titleCtrl = TextEditingController();
  final _picker = ImagePicker();

  String _sourceLang = 'auto';
  String _dubMode = 'multi_speaker';
  String _narratorPreset = 'cinema_baritone';
  String _subStyle = 'cinema_gold';
  String _subMode = 'soft';
  String _outFormat = 'mkv';
  double _ducking = 0.22;
  bool _submitting = false;

  static const _langs = [
    ('auto', 'Avto'),
    ('zh', 'Xitoy'),
    ('en', 'Ingliz'),
    ('ru', 'Rus'),
    ('ko', 'Koreys'),
  ];

  Future<void> _pickAndUpload() async {
    final picked = await _picker.pickVideo(source: ImageSource.gallery);
    if (picked == null) return;
    final uploadedPath = await widget.viewModel.uploadVideo(File(picked.path));
    if (uploadedPath != null && mounted) {
      setState(() {
        _pathCtrl.text = uploadedPath;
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
    final job = await widget.viewModel.startDubbing({
      'title': _titleCtrl.text.trim().isEmpty ? null : _titleCtrl.text.trim(),
      'source_path': _pathCtrl.text.trim(),
      'source_language': _sourceLang,
      'dub_mode': _dubMode,
      'engine_mode': 'free',
      'narrator_preset': _narratorPreset,
      'subtitle_style': _subStyle,
      'subtitle_mode': _subMode,
      'output_format': _outFormat,
      'ducking_level': _ducking,
      'use_embedded_subtitles': true,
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
    return ListenableBuilder(
      listenable: widget.viewModel,
      builder: (context, _) {
        final vm = widget.viewModel;
        return ListView(
          padding: const EdgeInsets.all(16),
          children: [
            _ConnectionBanner(vm: vm),
            const SizedBox(height: 14),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      '1. Film / Anime Tanlash',
                      style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                    ),
                    const SizedBox(height: 10),
                    SizedBox(
                      width: double.infinity,
                      child: FilledButton.tonalIcon(
                        onPressed: vm.isUploading ? null : _pickAndUpload,
                        icon: vm.isUploading
                            ? const SizedBox(
                                width: 16,
                                height: 16,
                                child: CircularProgressIndicator(strokeWidth: 2),
                              )
                            : const Icon(Icons.video_library_rounded),
                        label: Text(
                          vm.isUploading
                              ? 'Serverga yuklanmoqda...'
                              : 'Telefondan Video Yuklash',
                        ),
                      ),
                    ),
                    const SizedBox(height: 10),
                    TextField(
                      controller: _pathCtrl,
                      decoration: const InputDecoration(
                        labelText: 'Yoki serverdagi fayl yo‘li (1–2 soatlik)',
                        hintText: '/home/admin3011/Videos/anime.mkv',
                      ),
                    ),
                    const SizedBox(height: 10),
                    TextField(
                      controller: _titleCtrl,
                      decoration: const InputDecoration(
                        labelText: 'Loyiha nomi (ixtiyoriy)',
                        hintText: 'Masalan: Demon Slayer 1-qism',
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
                      '2. Asl Til → O‘zbekcha Dublyaj',
                      style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                    ),
                    const SizedBox(height: 10),
                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: _langs.map((item) {
                        final selected = _sourceLang == item.$1;
                        return ChoiceChip(
                          label: Text(item.$2),
                          selected: selected,
                          selectedColor: UzDubTheme.cinemaGold.withValues(alpha: 0.25),
                          onSelected: (_) => setState(() => _sourceLang = item.$1),
                        );
                      }).toList(),
                    ),
                    const SizedBox(height: 14),
                    const Text(
                      '3. Dublyaj Ovoz Uslubi',
                      style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                    ),
                    const SizedBox(height: 8),
                    SegmentedButton<String>(
                      segments: const [
                        ButtonSegment(
                          value: 'multi_speaker',
                          label: Text('Ko‘p Ovozli'),
                          icon: Icon(Icons.groups_rounded),
                        ),
                        ButtonSegment(
                          value: 'single_narrator',
                          label: Text('1-Diktor'),
                          icon: Icon(Icons.mic_rounded),
                        ),
                      ],
                      selected: {_dubMode},
                      onSelectionChanged: (s) => setState(() => _dubMode = s.first),
                    ),
                    const SizedBox(height: 12),
                    DropdownButtonFormField<String>(
                      initialValue: _narratorPreset,
                      decoration: const InputDecoration(labelText: 'Asosiy Studiya Ovozi'),
                      items: vm.voices
                          .map((v) => DropdownMenuItem(value: v.id, child: Text(v.name)))
                          .toList(),
                      onChanged: (v) {
                        if (v != null) setState(() => _narratorPreset = v);
                      },
                    ),
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        Expanded(
                          child: DropdownButtonFormField<String>(
                            initialValue: _subStyle,
                            decoration: const InputDecoration(labelText: 'Subtitr Dizayni'),
                            items: vm.subtitleStyles
                                .map((s) => DropdownMenuItem(value: s.id, child: Text(s.name)))
                                .toList(),
                            onChanged: (v) {
                              if (v != null) setState(() => _subStyle = v);
                            },
                          ),
                        ),
                        const SizedBox(width: 10),
                        SizedBox(
                          width: 110,
                          child: DropdownButtonFormField<String>(
                            initialValue: _outFormat,
                            decoration: const InputDecoration(labelText: 'Format'),
                            items: const [
                              DropdownMenuItem(value: 'mkv', child: Text('MKV')),
                              DropdownMenuItem(value: 'mp4', child: Text('MP4')),
                            ],
                            onChanged: (v) {
                              if (v != null) setState(() => _outFormat = v);
                            },
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 12),
                    DropdownButtonFormField<String>(
                      initialValue: _subMode,
                      decoration: const InputDecoration(labelText: 'Subtitr Rejimi'),
                      items: const [
                        DropdownMenuItem(value: 'soft', child: Text('Yumshoq (Tezkor · Dual-Audio)')),
                        DropdownMenuItem(value: 'hard', child: Text('Videoga chizilgan (Hardsub)')),
                        DropdownMenuItem(value: 'both', child: Text('Ikkalasi (MKV)')),
                      ],
                      onChanged: (v) {
                        if (v != null) setState(() => _subMode = v);
                      },
                    ),
                    const SizedBox(height: 10),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Text('Fon musiqasi (BGM/SFX):', style: TextStyle(fontSize: 13)),
                        Text(
                          '${(_ducking * 100).round()}%',
                          style: const TextStyle(
                            color: UzDubTheme.cinemaGold,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ],
                    ),
                    Slider(
                      value: _ducking,
                      min: 0.05,
                      max: 0.55,
                      divisions: 10,
                      onChanged: (v) => setState(() => _ducking = v),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),
            SizedBox(
              height: 52,
              child: FilledButton.icon(
                style: FilledButton.styleFrom(
                  backgroundColor: UzDubTheme.cinemaGold,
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
                    : const Icon(Icons.auto_awesome_rounded),
                label: const Text(
                  'O‘zbekcha Dublyajni Boshlash',
                  style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15),
                ),
              ),
            ),
            if (vm.errorMessage.isNotEmpty) ...[
              const SizedBox(height: 12),
              Text(
                vm.errorMessage,
                style: const TextStyle(color: Colors.redAccent, fontSize: 12),
              ),
            ],
          ],
        );
      },
    );
  }
}

class _ConnectionBanner extends StatelessWidget {
  const _ConnectionBanner({required this.vm});

  final StudioViewModel vm;

  @override
  Widget build(BuildContext context) {
    final ok = vm.isConnected;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        color: ok
            ? UzDubTheme.emerald.withValues(alpha: 0.12)
            : Colors.orange.withValues(alpha: 0.14),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: ok
              ? UzDubTheme.emerald.withValues(alpha: 0.35)
              : Colors.orange.withValues(alpha: 0.4),
        ),
      ),
      child: Row(
        children: [
          Icon(
            ok ? Icons.check_circle_rounded : Icons.cloud_off_rounded,
            size: 18,
            color: ok ? UzDubTheme.emerald : Colors.orangeAccent,
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              ok ? vm.statusNote : 'Server ulanmagan (${vm.serverUrl})',
              style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
            ),
          ),
          IconButton(
            visualDensity: VisualDensity.compact,
            onPressed: vm.refreshAll,
            icon: const Icon(Icons.refresh_rounded, size: 18),
          ),
        ],
      ),
    );
  }
}
