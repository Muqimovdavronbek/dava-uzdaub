import 'package:flutter/material.dart';

import 'data/repositories/studio_repository.dart';
import 'ui/core/theme.dart';
import 'ui/features/studio/view_models/studio_view_model.dart';
import 'ui/features/studio/views/dubbing_screen.dart';
import 'ui/features/studio/views/jobs_screen.dart';
import 'ui/features/studio/views/settings_screen.dart';
import 'ui/features/studio/views/subtitles_screen.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const UzDubApp());
}

class UzDubApp extends StatefulWidget {
  const UzDubApp({super.key});

  @override
  State<UzDubApp> createState() => _UzDubAppState();
}

class _UzDubAppState extends State<UzDubApp> {
  late final StudioViewModel _viewModel;

  @override
  void initState() {
    super.initState();
    _viewModel = StudioViewModel(repository: StudioRepository())..init();
  }

  @override
  void dispose() {
    _viewModel.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Dava Uzdaub',
      debugShowCheckedModeBanner: false,
      theme: UzDubTheme.build(),
      home: _HomeShell(viewModel: _viewModel),
    );
  }
}

class _HomeShell extends StatefulWidget {
  const _HomeShell({required this.viewModel});

  final StudioViewModel viewModel;

  @override
  State<_HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<_HomeShell> {
  int _tabIndex = 0;

  static const _titles = [
    'Dava Uzdaub · Dublyaj',
    'Dava Uzdaub · Subtitr',
    'Dava Uzdaub · Loyihalar',
    'Dava Uzdaub · Server',
  ];

  @override
  Widget build(BuildContext context) {
    final screens = [
      DubbingScreen(viewModel: widget.viewModel),
      SubtitlesScreen(viewModel: widget.viewModel),
      JobsScreen(viewModel: widget.viewModel),
      SettingsScreen(viewModel: widget.viewModel),
    ];

    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(6),
              decoration: BoxDecoration(
                color: UzDubTheme.cinemaGold,
                borderRadius: BorderRadius.circular(8),
              ),
              child: const Icon(Icons.movie_creation_rounded, size: 18, color: Colors.black),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Text(_titles[_tabIndex], overflow: TextOverflow.ellipsis),
            ),
          ],
        ),
      ),
      body: IndexedStack(index: _tabIndex, children: screens),
      bottomNavigationBar: NavigationBar(
        backgroundColor: UzDubTheme.surface,
        selectedIndex: _tabIndex,
        onDestinationSelected: (i) => setState(() => _tabIndex = i),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.record_voice_over_outlined),
            selectedIcon: Icon(Icons.record_voice_over_rounded),
            label: 'Dublyaj',
          ),
          NavigationDestination(
            icon: Icon(Icons.subtitles_outlined),
            selectedIcon: Icon(Icons.subtitles_rounded),
            label: 'Subtitr',
          ),
          NavigationDestination(
            icon: Icon(Icons.video_library_outlined),
            selectedIcon: Icon(Icons.video_library_rounded),
            label: 'Loyihalar',
          ),
          NavigationDestination(
            icon: Icon(Icons.settings_outlined),
            selectedIcon: Icon(Icons.settings_rounded),
            label: 'Server',
          ),
        ],
      ),
    );
  }
}
