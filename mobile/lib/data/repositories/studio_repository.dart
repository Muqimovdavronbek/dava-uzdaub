import 'dart:io';

import 'package:shared_preferences/shared_preferences.dart';

import '../models/studio_models.dart';
import '../services/uzdub_api_service.dart';

class StudioRepository {
  StudioRepository({UzDubApiService? apiService})
      : _api = apiService ?? UzDubApiService();

  static const _serverUrlKey = 'uzdub_server_url';
  static const defaultServerUrl = 'http://192.168.1.100:8000';

  final UzDubApiService _api;
  String _serverUrl = defaultServerUrl;

  String get serverUrl => _serverUrl;

  Future<String> loadServerUrl() async {
    final prefs = await SharedPreferences.getInstance();
    _serverUrl = prefs.getString(_serverUrlKey) ?? defaultServerUrl;
    return _serverUrl;
  }

  Future<void> saveServerUrl(String url) async {
    final clean = url.trim().replaceAll(RegExp(r'/+$'), '');
    _serverUrl = clean.isEmpty ? defaultServerUrl : clean;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_serverUrlKey, _serverUrl);
  }

  Future<Map<String, dynamic>> checkHealth() => _api.checkHealth(_serverUrl);

  Future<(List<VoicePreset>, List<SubtitleStyleItem>)> fetchPresets() =>
      _api.fetchPresets(_serverUrl);

  Future<List<JobItem>> listJobs() => _api.listJobs(_serverUrl);

  Future<JobItem> getJob(String id) => _api.getJob(_serverUrl, id);

  Future<List<SegmentItem>> getSegments(String id) =>
      _api.getSegments(_serverUrl, id);

  Future<Map<String, dynamic>> uploadVideo(File file) =>
      _api.uploadVideo(_serverUrl, file);

  Future<JobItem> createDubbingJob(Map<String, dynamic> payload) =>
      _api.createDubbingJob(_serverUrl, payload);

  Future<JobItem> createSubtitleJob(Map<String, dynamic> payload) =>
      _api.createSubtitleJob(_serverUrl, payload);

  Future<void> updateSegment(String jobId, int segId, String text) =>
      _api.updateSegment(_serverUrl, jobId, segId, text);

  Future<void> pauseJob(String id) => _api.postAction(_serverUrl, '/api/jobs/$id/pause');
  Future<void> resumeJob(String id) => _api.postAction(_serverUrl, '/api/jobs/$id/resume');
  Future<void> rerenderJob(String id) => _api.postAction(_serverUrl, '/api/jobs/$id/rerender');

  Future<void> upgradeToDubbing(String id) => _api.postAction(
        _serverUrl,
        '/api/jobs/$id/upgrade-to-dubbing',
        {
          'dub_mode': 'multi_speaker',
          'narrator_preset': 'cinema_baritone',
          'ducking_level': 0.22,
          'subtitle_mode': 'soft',
          'output_format': 'mkv',
        },
      );

  Future<void> deleteJob(String id) => _api.deleteJob(_serverUrl, id);

  Future<List<int>> downloadBytes(String jobId, String kind) =>
      _api.downloadBytes(_serverUrl, jobId, kind);

  String downloadUrl(String jobId, String kind) =>
      _api.downloadUrl(_serverUrl, jobId, kind);
}
