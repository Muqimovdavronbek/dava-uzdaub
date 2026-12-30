import 'dart:async';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:path_provider/path_provider.dart';
import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../../data/models/studio_models.dart';
import '../../../../ui/core/theme.dart';
import '../view_models/studio_view_model.dart';

class JobDetailScreen extends StatefulWidget {
  const JobDetailScreen({
    super.key,
    required this.jobId,
    required this.viewModel,
  });

  final String jobId;
  final StudioViewModel viewModel;

  @override
  State<JobDetailScreen> createState() => _JobDetailScreenState();
}

class _JobDetailScreenState extends State<JobDetailScreen> {
  JobItem? _job;
  List<SegmentItem> _segments = const [];
  bool _loading = true;
  Timer? _timer;

  @override
  void initState() {
    super.initState();
    _load();
    _timer = Timer.periodic(const Duration(seconds: 4), (_) {
      if (_job == null || _job!.isWorking) {
        _load(silent: true);
      }
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _load({bool silent = false}) async {
    if (!silent) setState(() => _loading = true);
    try {
      final repo = widget.viewModel.repository;
      final j = await repo.getJob(widget.jobId);
      final segs = await repo.getSegments(widget.jobId);
      if (mounted) {
        setState(() {
          _job = j;
          _segments = segs;
          _loading = false;
        });
      }
    } catch (_) {
      if (mounted && !silent) setState(() => _loading = false);
    }
  }

  Future<void> _openDownload(String kind) async {
    final url = widget.viewModel.repository.downloadUrl(widget.jobId, kind);
    await launchUrl(Uri.parse(url), mode: LaunchMode.externalApplication);
  }

  Future<void> _shareSubtitleFile(String kind) async {
    try {
      final bytes = await widget.viewModel.repository.downloadBytes(widget.jobId, kind);
      final dir = await getTemporaryDirectory();
      final f = File('${dir.path}/${_job?.title ?? widget.jobId}.$kind');
      await f.writeAsBytes(bytes);
      await Share.shareXFiles([XFile(f.path)], text: 'UzDub Studio $kind subtitr');
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$e')));
      }
    }
  }

  Future<void> _editSegmentDialog(SegmentItem seg) async {
    final ctrl = TextEditingController(text: seg.uzbekText);
    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text('${formatTimecode(seg.startSec)} → ${formatTimecode(seg.endSec)}'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(seg.sourceText, style: const TextStyle(fontSize: 12, color: Colors.white60)),
            const SizedBox(height: 10),
            TextField(
              controller: ctrl,
              maxLines: 3,
              decoration: const InputDecoration(labelText: 'Tarjima / Subtitr matni'),
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Bekor')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Saqlash')),
        ],
      ),
    );
    if (saved == true) {
      await widget.viewModel.repository.updateSegment(widget.jobId, seg.id, ctrl.text.trim());
      await _load(silent: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final job = _job;
    return Scaffold(
      appBar: AppBar(
        title: Text(job?.title ?? 'Loyiha'),
        actions: [
          IconButton(onPressed: _load, icon: const Icon(Icons.refresh_rounded)),
        ],
      ),
      body: _loading || job == null
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.all(16),
              children: [
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              job.displayPair,
                              style: const TextStyle(
                                fontWeight: FontWeight.w700,
                                color: UzDubTheme.cinemaGold,
                              ),
                            ),
                            Text(
                              '${job.progress.round()}%',
                              style: const TextStyle(fontWeight: FontWeight.w800),
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        LinearProgressIndicator(
                          value: (job.progress / 100.0).clamp(0.02, 1.0),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        const SizedBox(height: 8),
                        Text(job.stageMessage, style: const TextStyle(fontSize: 12, color: Colors.white70)),
                        if (job.errorMessage.isNotEmpty)
                          Padding(
                            padding: const EdgeInsets.only(top: 6),
                            child: Text(
                              job.errorMessage,
                              style: const TextStyle(fontSize: 12, color: Colors.redAccent),
                            ),
                          ),
                        const SizedBox(height: 12),
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: [
                            if (job.isWorking)
                              OutlinedButton.icon(
                                onPressed: () => widget.viewModel.repository.pauseJob(job.id).then((_) => _load()),
                                icon: const Icon(Icons.pause_rounded, size: 16),
                                label: const Text('Pauza'),
                              )
                            else ...[
                              if (job.status == 'paused' || job.status == 'failed')
                                FilledButton.icon(
                                  onPressed: () => widget.viewModel.repository.resumeJob(job.id).then((_) => _load()),
                                  icon: const Icon(Icons.play_arrow_rounded, size: 16),
                                  label: const Text('Davom ettirish'),
                                ),
                              OutlinedButton.icon(
                                onPressed: () => widget.viewModel.repository.rerenderJob(job.id).then((_) => _load()),
                                icon: const Icon(Icons.autorenew_rounded, size: 16),
                                label: const Text('Qayta Yig‘ish'),
                              ),
                              if (job.isSubtitleOnly)
                                FilledButton.icon(
                                  style: FilledButton.styleFrom(
                                    backgroundColor: UzDubTheme.cinemaGold,
                                    foregroundColor: Colors.black,
                                  ),
                                  onPressed: () => widget.viewModel.repository
                                      .upgradeToDubbing(job.id)
                                      .then((_) => _load()),
                                  icon: const Icon(Icons.record_voice_over_rounded, size: 16),
                                  label: const Text('O‘zbekcha Dublyaj Qo‘shish'),
                                ),
                            ],
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
                if (job.status == 'completed') ...[
                  const SizedBox(height: 12),
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(14),
                      child: Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: [
                          if (job.outputVideoPath.isNotEmpty)
                            FilledButton.icon(
                              onPressed: () => _openDownload('video'),
                              icon: const Icon(Icons.download_rounded, size: 18),
                              label: Text('16:9 Video (${job.outputFormat.toUpperCase()})'),
                            ),
                          OutlinedButton.icon(
                            onPressed: () => _shareSubtitleFile('ass'),
                            icon: const Icon(Icons.share_rounded, size: 16),
                            label: const Text('ASS Ulashish'),
                          ),
                          OutlinedButton.icon(
                            onPressed: () => _shareSubtitleFile('srt'),
                            icon: const Icon(Icons.share_rounded, size: 16),
                            label: const Text('SRT Ulashish'),
                          ),
                        ],
                      ),
                    ),
                  ),
                ],
                const SizedBox(height: 14),
                Text(
                  'Dialoglar va Subtitrlar (${_segments.length})',
                  style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                ),
                const SizedBox(height: 8),
                ..._segments.take(150).map(
                  (seg) => Card(
                    margin: const EdgeInsets.only(bottom: 8),
                    child: ListTile(
                      onTap: () => _editSegmentDialog(seg),
                      title: Text(
                        seg.uzbekText.isEmpty ? seg.sourceText : seg.uzbekText,
                        style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w600),
                      ),
                      subtitle: Padding(
                        padding: const EdgeInsets.only(top: 4),
                        child: Text(
                          '${formatTimecode(seg.startSec)} → ${formatTimecode(seg.endSec)} · ${seg.sourceText}',
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 11, color: Colors.white54),
                        ),
                      ),
                      trailing: const Icon(Icons.edit_rounded, size: 16, color: Colors.white54),
                    ),
                  ),
                ),
              ],
            ),
    );
  }
}
