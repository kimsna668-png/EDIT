import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kiksma_ai_video_studio_mobile/app.dart';

void main() {
  testWidgets('App boots with 6 bottom navigation destinations', (tester) async {
    await tester.pumpWidget(const ProviderScope(child: KiksmaStudioApp()));
    await tester.pumpAndSettle();

    expect(find.text('Home'), findsOneWidget);
    expect(find.text('Translate'), findsOneWidget);
    expect(find.text('Recap'), findsOneWidget);
    expect(find.text('Voice'), findsOneWidget);
    expect(find.text('Projects'), findsOneWidget);
    expect(find.text('Settings'), findsOneWidget);
  });
}
