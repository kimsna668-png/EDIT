import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:uuid/uuid.dart';

import '../core/storage/secure_storage_service.dart';
import '../models/project_model.dart';
import '../models/settings_model.dart';
import '../models/subtitle_model.dart';

final secureStorageProvider = Provider<SecureStorageService>(
  (ref) => SecureStorageService(),
);

class SettingsNotifier extends StateNotifier<AppSettings> {
  SettingsNotifier() : super(const AppSettings());

  void update(AppSettings Function(AppSettings current) transform) {
    state = transform(state);
  }
}

final settingsProvider = StateNotifierProvider<SettingsNotifier, AppSettings>(
  (ref) => SettingsNotifier(),
);

final activeTtsCapabilityProvider = Provider<TtsProviderCapability>((ref) {
  final providerId = ref.watch(settingsProvider.select((s) => s.ttsProvider));
  return kTtsProviders.firstWhere(
    (p) => p.id == providerId,
    orElse: () => kTtsProviders.first,
  );
});

class ProjectsNotifier extends StateNotifier<List<StudioProject>> {
  ProjectsNotifier() : super(const []);

  final _uuid = const Uuid();

  StudioProject createProject({
    required String title,
    required ProjectType type,
    String sourceLanguage = 'auto',
    String targetLanguage = 'km',
    VideoMetadataModel? video,
  }) {
    final now = DateTime.now();
    final project = StudioProject(
      id: _uuid.v4(),
      title: title,
      type: type,
      status: ProjectStatus.draft,
      createdAt: now,
      updatedAt: now,
      sourceLanguage: sourceLanguage,
      targetLanguage: targetLanguage,
      video: video,
    );
    state = [project, ...state];
    return project;
  }

  void updateProject(StudioProject updated) {
    state = [
      for (final p in state)
        if (p.id == updated.id) updated else p,
    ];
  }

  void renameProject(String id, String newTitle) {
    state = [
      for (final p in state)
        if (p.id == id)
          p.copyWith(title: newTitle, updatedAt: DateTime.now())
        else
          p,
    ];
  }

  void deleteProject(String id) {
    state = state.where((p) => p.id != id).toList();
  }
}

final projectsProvider =
    StateNotifierProvider<ProjectsNotifier, List<StudioProject>>(
  (ref) => ProjectsNotifier(),
);

final activeProjectIdProvider = StateProvider<String?>((ref) => null);

final activeProjectProvider = Provider<StudioProject?>((ref) {
  final id = ref.watch(activeProjectIdProvider);
  if (id == null) return null;
  final projects = ref.watch(projectsProvider);
  for (final p in projects) {
    if (p.id == id) return p;
  }
  return null;
});

class SubtitlesNotifier extends StateNotifier<List<SubtitleSegment>> {
  SubtitlesNotifier() : super(const []);

  void setSegments(List<SubtitleSegment> segments) {
    state = segments;
  }

  void updateSegment(int index, SubtitleSegment updated) {
    state = [
      for (final seg in state)
        if (seg.index == index) updated else seg,
    ];
  }

  void searchAndReplace(String query, String replacement, {bool inTranslated = true}) {
    if (query.isEmpty) return;
    state = [
      for (final seg in state)
        inTranslated
            ? seg.copyWith(
                translatedText: seg.translatedText.replaceAll(query, replacement),
              )
            : seg.copyWith(
                originalText: seg.originalText.replaceAll(query, replacement),
              ),
    ];
  }
}

final subtitlesProvider =
    StateNotifierProvider<SubtitlesNotifier, List<SubtitleSegment>>(
  (ref) => SubtitlesNotifier(),
);

class SpeakersNotifier extends StateNotifier<List<SpeakerVoiceConfig>> {
  SpeakersNotifier()
      : super(const [
          SpeakerVoiceConfig(
            speakerId: 'Speaker 1',
            gender: 'Female',
            voiceId: 'km-KH-SreymomNeural',
            voiceName: 'Sreymom (Khmer Natural Female)',
          ),
          SpeakerVoiceConfig(
            speakerId: 'Speaker 2',
            gender: 'Male',
            voiceId: 'km-KH-PisethNeural',
            voiceName: 'Piseth (Khmer Natural Male)',
          ),
        ]);

  void updateSpeaker(SpeakerVoiceConfig updated) {
    state = [
      for (final s in state)
        if (s.speakerId == updated.speakerId) updated else s,
    ];
  }

  void addSpeaker(SpeakerVoiceConfig speaker) {
    state = [...state, speaker];
  }
}

final speakersProvider =
    StateNotifierProvider<SpeakersNotifier, List<SpeakerVoiceConfig>>(
  (ref) => SpeakersNotifier(),
);
