import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import '../models/studio_models.dart';

class UzDubApiService {
  UzDubApiService({http.Client? client}) : _client = client ?? http.Client();

  final http.Client _client;

  Uri _uri(String baseUrl, String path) {
    final cleanBase = baseUrl.trim().replaceAll(RegExp(r'/+$'), '');
    return Uri.parse('$cleanBase$path');
  }

  Future<Map<String, dynamic>> checkHealth(String baseUrl) async {
    final res = await _client
        .get(_uri(baseUrl, '/api/health'))
        .timeout(const Duration(seconds: 8));
    if (res.statusCode != 200) {
      throw Exception('Server javob bermadi (${res.statusCode})');
    }
    return jsonDecode(res.body) as Map<String, dynamic>;
  }

  Future<(List<VoicePreset>, List<SubtitleStyleItem>)> fetchPresets(
    String baseUrl,
  ) async {
    final res = await _client
        .get(_uri(baseUrl, '/api/voices/presets'))
        .timeout(const Duration(seconds: 10));
    if (res.statusCode != 200) {
      throw Exception('Ovozlar ro‘yxati yuklanmadi (${res.statusCode})');
    }
    final data = jsonDecode(res.body) as Map<String, dynamic>;
    final voices = (data['voices'] as List<dynamic>? ?? [])
        .map((e) => VoicePreset.fromJson(e as Map<String, dynamic>))
        .toList();
    final styles = (data['subtitle_styles'] as List<dynamic>? ?? [])
        .map((e) => SubtitleStyleItem.fromJson(e as Map<String, dynamic>))
        .toList();
    return (voices, styles);
  }

  Future<List<JobItem>> listJobs(String baseUrl) async {
    final res = await _client
        .get(_uri(baseUrl, '/api/jobs'))
        .timeout(const Duration(seconds: 10));
    if (res.statusCode != 200) {
      throw Exception('Loyihalar yuklanmadi (${res.statusCode})');
    }
    final list = jsonDecode(res.body) as List<dynamic>;
    return list
        .map((e) => JobItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<JobItem> getJob(String baseUrl, String jobId) async {
    final res = await _client
        .get(_uri(baseUrl, '/api/jobs/$jobId'))
        .timeout(const Duration(seconds: 10));
    if (res.statusCode != 200) {
      throw Exception('Loyiha topilmadi (${res.statusCode})');
    }
    return JobItem.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
  }

  Future<List<SegmentItem>> getSegments(String baseUrl, String jobId) async {
    final res = await _client
        .get(_uri(baseUrl, '/api/jobs/$jobId/segments'))
        .timeout(const Duration(seconds: 15));
    if (res.statusCode != 200) {
      throw Exception('Dialoglar yuklanmadi (${res.statusCode})');
    }
    final list = jsonDecode(res.body) as List<dynamic>;
    return list
        .map((e) => SegmentItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<Map<String, dynamic>> uploadVideo(String baseUrl, File file) async {
    final req = http.MultipartRequest('POST', _uri(baseUrl, '/api/jobs/upload'));
    req.files.add(await http.MultipartFile.fromPath('file', file.path));
    final streamed = await req.send().timeout(const Duration(minutes: 15));
    final body = await streamed.stream.bytesToString();
    if (streamed.statusCode != 200) {
      throw Exception('Video yuklashda xato (${streamed.statusCode}): $body');
    }
    return jsonDecode(body) as Map<String, dynamic>;
  }

  Future<JobItem> createDubbingJob(
    String baseUrl,
    Map<String, dynamic> payload,
  ) async {
    final res = await _client.post(
      _uri(baseUrl, '/api/jobs'),
      headers: {'Content-Type': 'application/json; charset=UTF-8'},
      body: jsonEncode(payload),
    );
    if (res.statusCode != 200 && res.statusCode != 201) {
      throw Exception(_extractError(res));
    }
    return JobItem.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
  }

  Future<JobItem> createSubtitleJob(
    String baseUrl,
    Map<String, dynamic> payload,
  ) async {
    final res = await _client.post(
      _uri(baseUrl, '/api/jobs/subtitle'),
      headers: {'Content-Type': 'application/json; charset=UTF-8'},
      body: jsonEncode(payload),
    );
    if (res.statusCode != 200 && res.statusCode != 201) {
      throw Exception(_extractError(res));
    }
    return JobItem.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
  }

  Future<void> updateSegment(
    String baseUrl,
    String jobId,
    int segId,
    String uzbekText,
  ) async {
    final res = await _client.patch(
      _uri(baseUrl, '/api/jobs/$jobId/segments/$segId'),
      headers: {'Content-Type': 'application/json; charset=UTF-8'},
      body: jsonEncode({'uzbek_text': uzbekText}),
    );
    if (res.statusCode != 200) {
      throw Exception(_extractError(res));
    }
  }

  Future<void> postAction(String baseUrl, String path, [Map<String, dynamic>? body]) async {
    final res = await _client.post(
      _uri(baseUrl, path),
      headers: {'Content-Type': 'application/json; charset=UTF-8'},
      body: body != null ? jsonEncode(body) : null,
    );
    if (res.statusCode != 200 && res.statusCode != 201) {
      throw Exception(_extractError(res));
    }
  }

  Future<void> deleteJob(String baseUrl, String jobId) async {
    final res = await _client.delete(_uri(baseUrl, '/api/jobs/$jobId'));
    if (res.statusCode != 200) {
      throw Exception(_extractError(res));
    }
  }

  Future<List<int>> downloadBytes(String baseUrl, String jobId, String kind) async {
    final res = await _client
        .get(_uri(baseUrl, '/api/jobs/$jobId/download/$kind'))
        .timeout(const Duration(minutes: 2));
    if (res.statusCode != 200) {
      throw Exception('Faylni yuklab bo‘lmadi (${res.statusCode})');
    }
    return res.bodyBytes;
  }

  String downloadUrl(String baseUrl, String jobId, String kind) {
    return _uri(baseUrl, '/api/jobs/$jobId/download/$kind').toString();
  }

  String _extractError(http.Response res) {
    try {
      final parsed = jsonDecode(res.body) as Map<String, dynamic>;
      if (parsed['detail'] != null) return parsed['detail'].toString();
    } catch (_) {}
    return 'Server xatosi (${res.statusCode})';
  }
}
