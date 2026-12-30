import 'dart:async';
import 'dart:io';

import 'package:flutter/foundation.dart';

import '../../../../data/models/studio_models.dart';
import '../../../../data/repositories/studio_repository.dart';

class StudioViewModel extends ChangeNotifier {
  StudioViewModel({required StudioRepository repository}) : _repo = repository;

  final StudioRepository _repo;
  Timer? _pollTimer;

  bool isConnected = false;
  bool isLoading = false;
  bool isUploading = false;
  String statusNote = 'Serverga ulanilmoqda...';
  String errorMessage = '';

  List<JobItem> jobs = const [];
  List<VoicePreset> voices = const [
    VoicePreset(
      id: 'cinema_baritone',
      name: 'Kino Diktor (Bariton)',
      gender: 'male',
      description: 'Klassik o‘zbek kino-dublyaj diktori',
    ),
    VoicePreset(
      id: 'hero_male',
      name: 'Bosh Qahramon (Erkak)',
      gender: 'male',
      description: 'Tiniq va energetik qahramon ovozi',
    ),
    VoicePreset(
      id: 'anime_youth_male',
      name: 'Yosh Yigit / Anime',
      gender: 'male',
      description: 'Dinamik anime bosh qahramoni',
    ),
    VoicePreset(
      id: 'hero_female',
      name: 'Bosh Qahramon (Ayol)',
      gender: 'female',
      description: 'Mayin va tabiiy ayol ovozi',
    ),
    VoicePreset(
      id: 'anime_girl',
      name: 'Qizaloq / Anime Ayol',
      gender: 'female',
      description: 'Yorqin va jonli anime qiz ovozi',
    ),
    VoicePreset(
      id: 'warm_female',
      name: 'Vazmin Ayol / Hikoyachi',
      gender: 'female',
      description: 'Iliq va bosiq hikoyachi ovozi',
    ),
  ];

  List<SubtitleStyleItem> subtitleStyles = const [
    SubtitleStyleItem(
      id: 'cinema_gold',
      name: 'Kino Oltin (Cinema Gold)',
      description: 'Iliq oltin harflar, qora kontur',
    ),
    SubtitleStyleItem(
      id: 'anime_clean',
      name: 'Anime Studiya (Fansub)',
      description: 'Yorqin oq harflar, qalin kontur',
    ),
    SubtitleStyleItem(
      id: 'netflix_white',
      name: 'Streaming Quti (Netflix)',
      description: 'Qora fon ichida tiniq oq yozuv',
    ),
  ];

  String get serverUrl => _repo.serverUrl;
  StudioRepository get repository => _repo;

  Future<void> init() async {
    await _repo.loadServerUrl();
    await refreshAll();
    _pollTimer?.cancel();
    _pollTimer = Timer.periodic(const Duration(seconds: 5), (_) {
      if (isConnected) {
        refreshJobsQuiet();
      }
    });
  }

  Future<void> setServerUrl(String url) async {
    await _repo.saveServerUrl(url);
    await refreshAll();
  }

  Future<void> refreshAll() async {
    isLoading = true;
    errorMessage = '';
    notifyListeners();
    try {
      await _repo.checkHealth();
      final (v, s) = await _repo.fetchPresets();
      final j = await _repo.listJobs();
      if (v.isNotEmpty) voices = v;
      if (s.isNotEmpty) subtitleStyles = s;
      jobs = j;
      isConnected = true;
      statusNote = '0-Kalit Tayyor · Ulangan';
    } catch (e) {
      isConnected = false;
      statusNote = 'Serverga ulanilmadi';
      errorMessage =
          'UzDub server topilmadi ($serverUrl). Sozlamalarda kompyuter/server IP manzilini kiriting.';
    } finally {
      isLoading = false;
      notifyListeners();
    }
  }

  Future<void> refreshJobsQuiet() async {
    try {
      jobs = await _repo.listJobs();
      notifyListeners();
    } catch (_) {}
  }

  Future<String?> uploadVideo(File file) async {
    isUploading = true;
    errorMessage = '';
    notifyListeners();
    try {
      final res = await _repo.uploadVideo(file);
      return (res['source_path'] ?? '').toString();
    } catch (e) {
      errorMessage = e.toString();
      return null;
    } finally {
      isUploading = false;
      notifyListeners();
    }
  }

  Future<JobItem?> startDubbing(Map<String, dynamic> payload) async {
    errorMessage = '';
    notifyListeners();
    try {
      final job = await _repo.createDubbingJob(payload);
      await refreshJobsQuiet();
      return job;
    } catch (e) {
      errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  Future<JobItem?> startSubtitles(Map<String, dynamic> payload) async {
    errorMessage = '';
    notifyListeners();
    try {
      final job = await _repo.createSubtitleJob(payload);
      await refreshJobsQuiet();
      return job;
    } catch (e) {
      errorMessage = e.toString();
      notifyListeners();
      return null;
    }
  }

  Future<void> deleteJob(String id) async {
    await _repo.deleteJob(id);
    jobs = jobs.where((j) => j.id != id).toList();
    notifyListeners();
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    super.dispose();
  }
}
