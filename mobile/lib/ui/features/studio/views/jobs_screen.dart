import 'package:flutter/material.dart';

import '../../../../data/models/studio_models.dart';
import '../../../../ui/core/theme.dart';
import '../view_models/studio_view_model.dart';
import 'job_detail_screen.dart';

class JobsScreen extends StatelessWidget {
  const JobsScreen({super.key, required this.viewModel});

  final StudioViewModel viewModel;

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: viewModel,
      builder: (context, _) {
        final jobs = viewModel.jobs;
        return RefreshIndicator(
          onRefresh: viewModel.refreshAll,
          child: jobs.isEmpty
              ? ListView(
                  children: const [
                    SizedBox(height: 120),
                    Icon(Icons.movie_filter_outlined, size: 54, color: Colors.white24),
                    SizedBox(height: 12),
                    Center(
                      child: Text(
                        'Hali loyihalar yo‘q',
                        style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
                      ),
                    ),
                    SizedBox(height: 6),
                    Center(
                      child: Text(
                        'Dublyaj yoki Subtitr bo‘limidan yangi video boshlang',
                        style: TextStyle(fontSize: 12, color: Colors.white54),
                      ),
                    ),
                  ],
                )
              : ListView.separated(
                  padding: const EdgeInsets.all(16),
                  itemCount: jobs.length,
                  separatorBuilder: (_, _) => const SizedBox(height: 10),
                  itemBuilder: (context, index) {
                    final job = jobs[index];
                    return Card(
                      child: InkWell(
                        borderRadius: BorderRadius.circular(16),
                        onTap: () {
                          Navigator.of(context).push(
                            MaterialPageRoute(
                              builder: (_) => JobDetailScreen(
                                jobId: job.id,
                                viewModel: viewModel,
                              ),
                            ),
                          );
                        },
                        child: Padding(
                          padding: const EdgeInsets.all(14),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  Expanded(
                                    child: Text(
                                      job.title,
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      style: const TextStyle(
                                        fontWeight: FontWeight.w700,
                                        fontSize: 15,
                                      ),
                                    ),
                                  ),
                                  Container(
                                    padding: const EdgeInsets.symmetric(
                                      horizontal: 8,
                                      vertical: 3,
                                    ),
                                    decoration: BoxDecoration(
                                      color: (job.isSubtitleOnly
                                              ? UzDubTheme.skyAccent
                                              : UzDubTheme.cinemaGold)
                                          .withValues(alpha: 0.16),
                                      borderRadius: BorderRadius.circular(20),
                                    ),
                                    child: Text(
                                      job.isSubtitleOnly ? 'Subtitr' : 'Dublyaj',
                                      style: TextStyle(
                                        fontSize: 11,
                                        fontWeight: FontWeight.w700,
                                        color: job.isSubtitleOnly
                                            ? UzDubTheme.skyAccent
                                            : UzDubTheme.cinemaGold,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 6),
                              Text(
                                '${job.displayPair} · ${formatTimecode(job.durationSec)} · ${job.status}',
                                style: const TextStyle(fontSize: 12, color: Colors.white60),
                              ),
                              const SizedBox(height: 10),
                              LinearProgressIndicator(
                                value: (job.progress / 100.0).clamp(0.02, 1.0),
                                borderRadius: BorderRadius.circular(6),
                                color: job.status == 'completed'
                                    ? UzDubTheme.emerald
                                    : (job.isSubtitleOnly
                                        ? UzDubTheme.skyAccent
                                        : UzDubTheme.cinemaGold),
                              ),
                              const SizedBox(height: 6),
                              Row(
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  Expanded(
                                    child: Text(
                                      job.stageMessage,
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      style: const TextStyle(fontSize: 11, color: Colors.white54),
                                    ),
                                  ),
                                  Text(
                                    '${job.progress.round()}%',
                                    style: const TextStyle(
                                      fontSize: 12,
                                      fontWeight: FontWeight.bold,
                                      color: UzDubTheme.cinemaGold,
                                    ),
                                  ),
                                ],
                              ),
                            ],
                          ),
                        ),
                      ),
                    );
                  },
                ),
        );
      },
    );
  }
}
