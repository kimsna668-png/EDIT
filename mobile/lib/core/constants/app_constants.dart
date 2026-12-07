class AppConstants {
  AppConstants._();

  static const String appName = 'KIKSMA AI Video Studio';
  static const String appVersion = '1.0.0';

  // Default Android Emulator -> host machine FastAPI URL
  static const String defaultApiBaseUrl = 'http://10.0.2.2:8000';
  static const int chunkSizeBytes = 2 * 1024 * 1024; // 2 MB chunks for large video upload
  static const int maxUploadRetries = 3;

  static const List<String> supportedVideoExtensions = [
    'mp4',
    'mov',
    'mkv',
    'avi',
    'webm',
  ];

  static const List<String> supportedSubtitleExtensions = [
    'srt',
    'vtt',
    'ass',
    'txt',
  ];

  static const List<String> supportedEmotions = [
    'Neutral',
    'Happy',
    'Sad',
    'Angry',
    'Fear',
    'Excited',
    'Surprised',
    'Serious',
    'Romantic',
    'Whispering',
    'Crying',
  ];
}
