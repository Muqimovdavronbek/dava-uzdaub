import 'package:flutter_test/flutter_test.dart';
import 'package:uzdub_mobile/data/models/studio_models.dart';
import 'package:uzdub_mobile/main.dart';

void main() {
  test('JobItem parses subtitle target pair cleanly', () {
    final job = JobItem.fromJson({
      'id': 'abc123',
      'title': 'Chinese Anime Ep 1',
      'source_language': 'zh',
      'detected_language': 'zh',
      'task_type': 'subtitle_only',
      'subtitle_lang_mode': 'bilingual',
      'subtitle_target_language': 'en',
      'duration_sec': 1425,
    });
    expect(job.isSubtitleOnly, true);
    expect(job.displayPair, 'ZH → EN+ZH');
    expect(formatTimecode(job.durationSec), '23:45');
  });

  testWidgets('UzDubApp renders 4 studio navigation tabs', (tester) async {
    await tester.pumpWidget(const UzDubApp());
    expect(find.text('Dublyaj'), findsOneWidget);
    expect(find.text('Subtitr'), findsOneWidget);
    expect(find.text('Loyihalar'), findsOneWidget);
    expect(find.text('Server'), findsOneWidget);
  });
}
