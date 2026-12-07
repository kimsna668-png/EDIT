enum ProjectType { translation, recap, tts }

enum ProjectStatus { draft, uploading, processing, completed, failed }

enum AudioMixMode {
  muteOriginalUseDub, // Mode A
  preserveBgmReplaceDialogue, // Mode B
  mixOriginalAndDub, // Mode C
}

class VideoMetadataModel {
  const VideoMetadataModel({
    required this.fileName,
    required this.filePath,
    required this.fileSizeBytes,
    this.durationSeconds = 0,
    this.width = 0,
    this.height = 0,
    this.codec = '',
    this.thumbnailPath,
  });

  final String fileName;
  final String filePath;
  final int fileSizeBytes;
  final double durationSeconds;
  final int width;
  final int height;
  final String codec;
  final String? thumbnailPath;

  String get resolutionLabel =>
      (width > 0 && height > 0) ? '${width}x$height' : 'Unknown';

  String get formattedSize {
    final mb = fileSizeBytes / (1024 * 1024);
    if (mb >= 1024) {
      return '${(mb / 1024).toStringAsFixed(2)} GB';
    }
    return '${mb.toStringAsFixed(1)} MB';
  }
}

class StudioProject {
  const StudioProject({
    required this.id,
    required this.title,
    required this.type,
    required this.status,
    required this.createdAt,
    required this.updatedAt,
    this.sourceLanguage = 'auto',
    this.targetLanguage = 'km',
    this.progress = 0.0,
    this.currentStage = 'Ready',
    this.video,
    this.outputVideoUrl,
    this.outputSrtUrl,
    this.errorMessage,
  });

  final String id;
  final String title;
  final ProjectType type;
  final ProjectStatus status;
  final DateTime createdAt;
  final DateTime updatedAt;
  final String sourceLanguage;
  final String targetLanguage;
  final double progress;
  final String currentStage;
  final VideoMetadataModel? video;
  final String? outputVideoUrl;
  final String? outputSrtUrl;
  final String? errorMessage;

  StudioProject copyWith({
    String? title,
    ProjectStatus? status,
    DateTime? updatedAt,
    String? sourceLanguage,
    String? targetLanguage,
    double? progress,
    String? currentStage,
    VideoMetadataModel? video,
    String? outputVideoUrl,
    String? outputSrtUrl,
    String? errorMessage,
  }) {
    return StudioProject(
      id: id,
      title: title ?? this.title,
      type: type,
      status: status ?? this.status,
      createdAt: createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
      sourceLanguage: sourceLanguage ?? this.sourceLanguage,
      targetLanguage: targetLanguage ?? this.targetLanguage,
      progress: progress ?? this.progress,
      currentStage: currentStage ?? this.currentStage,
      video: video ?? this.video,
      outputVideoUrl: outputVideoUrl ?? this.outputVideoUrl,
      outputSrtUrl: outputSrtUrl ?? this.outputSrtUrl,
      errorMessage: errorMessage ?? this.errorMessage,
    );
  }
}
