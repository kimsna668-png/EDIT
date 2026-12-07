class SubtitleSegment {
  const SubtitleSegment({
    required this.index,
    required this.startTime,
    required this.endTime,
    required this.originalText,
    this.translatedText = '',
    this.speaker = 'Speaker 1',
    this.emotion = 'Neutral',
  });

  final int index;
  final String startTime; // Format: HH:MM:SS,mmm
  final String endTime;
  final String originalText;
  final String translatedText;
  final String speaker;
  final String emotion;

  SubtitleSegment copyWith({
    int? index,
    String? startTime,
    String? endTime,
    String? originalText,
    String? translatedText,
    String? speaker,
    String? emotion,
  }) {
    return SubtitleSegment(
      index: index ?? this.index,
      startTime: startTime ?? this.startTime,
      endTime: endTime ?? this.endTime,
      originalText: originalText ?? this.originalText,
      translatedText: translatedText ?? this.translatedText,
      speaker: speaker ?? this.speaker,
      emotion: emotion ?? this.emotion,
    );
  }
}

class SpeakerVoiceConfig {
  const SpeakerVoiceConfig({
    required this.speakerId,
    required this.gender,
    required this.voiceId,
    required this.voiceName,
    this.speed = 1.0,
    this.pitch = 0.0,
    this.emotion = 'Neutral',
    this.emotionIntensity = 1.0,
  });

  final String speakerId;
  final String gender;
  final String voiceId;
  final String voiceName;
  final double speed;
  final double pitch;
  final String emotion;
  final double emotionIntensity;

  SpeakerVoiceConfig copyWith({
    String? gender,
    String? voiceId,
    String? voiceName,
    double? speed,
    double? pitch,
    String? emotion,
    double? emotionIntensity,
  }) {
    return SpeakerVoiceConfig(
      speakerId: speakerId,
      gender: gender ?? this.gender,
      voiceId: voiceId ?? this.voiceId,
      voiceName: voiceName ?? this.voiceName,
      speed: speed ?? this.speed,
      pitch: pitch ?? this.pitch,
      emotion: emotion ?? this.emotion,
      emotionIntensity: emotionIntensity ?? this.emotionIntensity,
    );
  }
}
