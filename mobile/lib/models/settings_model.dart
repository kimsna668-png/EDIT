import '../core/constants/app_constants.dart';

class TtsProviderCapability {
  const TtsProviderCapability({
    required this.id,
    required this.name,
    required this.supportsKhmer,
    required this.supportsEmotion,
    required this.supportsPitch,
    required this.supportsSpeed,
    required this.supportedEmotions,
  });

  final String id;
  final String name;
  final bool supportsKhmer;
  final bool supportsEmotion;
  final bool supportsPitch;
  final bool supportsSpeed;
  final List<String> supportedEmotions;
}

class AppSettings {
  const AppSettings({
    this.apiBaseUrl = AppConstants.defaultApiBaseUrl,
    this.aiProvider = 'openai',
    this.originalLanguage = 'auto',
    this.targetLanguage = 'km',
    this.ttsProvider = 'edge_tts',
    this.voiceGender = 'female',
    this.defaultVoice = 'km-KH-SreymomNeural',
    this.videoQuality = '1080p',
    this.exportFolder = '/storage/emulated/0/Movies/KIKSMA',
    this.uiLocale = 'en',
    this.preferCloudGpu = true,
  });

  final String apiBaseUrl;
  final String aiProvider;
  final String originalLanguage;
  final String targetLanguage;
  final String ttsProvider;
  final String voiceGender;
  final String defaultVoice;
  final String videoQuality;
  final String exportFolder;
  final String uiLocale;
  final bool preferCloudGpu;

  AppSettings copyWith({
    String? apiBaseUrl,
    String? aiProvider,
    String? originalLanguage,
    String? targetLanguage,
    String? ttsProvider,
    String? voiceGender,
    String? defaultVoice,
    String? videoQuality,
    String? exportFolder,
    String? uiLocale,
    bool? preferCloudGpu,
  }) {
    return AppSettings(
      apiBaseUrl: apiBaseUrl ?? this.apiBaseUrl,
      aiProvider: aiProvider ?? this.aiProvider,
      originalLanguage: originalLanguage ?? this.originalLanguage,
      targetLanguage: targetLanguage ?? this.targetLanguage,
      ttsProvider: ttsProvider ?? this.ttsProvider,
      voiceGender: voiceGender ?? this.voiceGender,
      defaultVoice: defaultVoice ?? this.defaultVoice,
      videoQuality: videoQuality ?? this.videoQuality,
      exportFolder: exportFolder ?? this.exportFolder,
      uiLocale: uiLocale ?? this.uiLocale,
      preferCloudGpu: preferCloudGpu ?? this.preferCloudGpu,
    );
  }
}

const List<TtsProviderCapability> kTtsProviders = [
  TtsProviderCapability(
    id: 'edge_tts',
    name: 'Edge TTS (Khmer Natural)',
    supportsKhmer: true,
    supportsEmotion: false, // km-KH neural voices do not expose SSML emotion styles
    supportsPitch: true,
    supportsSpeed: true,
    supportedEmotions: ['Neutral'],
  ),
  TtsProviderCapability(
    id: 'azure_speech',
    name: 'Azure AI Speech',
    supportsKhmer: true,
    supportsEmotion: true, // Supported for voices/locales with StyleList
    supportsPitch: true,
    supportsSpeed: true,
    supportedEmotions: AppConstants.supportedEmotions,
  ),
  TtsProviderCapability(
    id: 'google_cloud_tts',
    name: 'Google Cloud TTS',
    supportsKhmer: true,
    supportsEmotion: false,
    supportsPitch: true,
    supportsSpeed: true,
    supportedEmotions: ['Neutral'],
  ),
  TtsProviderCapability(
    id: 'mms_tts_khm',
    name: 'Meta MMS-TTS Khmer (Offline/Local)',
    supportsKhmer: true,
    supportsEmotion: false,
    supportsPitch: false,
    supportsSpeed: true,
    supportedEmotions: ['Neutral'],
  ),
];
