import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/theme/app_theme.dart';
import '../../providers/studio_providers.dart';
import '../../widgets/gradient_card.dart';

class VoiceStudioScreen extends ConsumerStatefulWidget {
  const VoiceStudioScreen({super.key});

  @override
  ConsumerState<VoiceStudioScreen> createState() => _VoiceStudioScreenState();
}

class _VoiceStudioScreenState extends ConsumerState<VoiceStudioScreen> {
  final _textController = TextEditingController(
    text: 'សួស្តី! នេះគឺជាប្រព័ន្ធបង្កើតសំឡេងភាសាខ្មែរធម្មជាតិ KIKSMA AI។',
  );
  String _selectedVoice = 'km-KH-SreymomNeural';
  String _selectedEmotion = 'Neutral';
  double _speed = 1.0;
  double _pitch = 0.0;
  double _emotionIntensity = 1.0;
  String _outputFormat = 'mp3';

  @override
  void dispose() {
    _textController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final capability = ref.watch(activeTtsCapabilityProvider);
    final speakers = ref.watch(speakersProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Voice Studio & Khmer TTS')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // Dedicated Khmer Natural TTS
          GradientCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      'Khmer Natural TTS',
                      style:
                          TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
                    ),
                    StatusPill(
                      label: capability.name,
                      color: AppColors.primaryBlue,
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  value: _selectedVoice,
                  decoration: const InputDecoration(labelText: 'Khmer Voice'),
                  items: const [
                    DropdownMenuItem(
                      value: 'km-KH-SreymomNeural',
                      child: Text('km-KH-SreymomNeural (Female)'),
                    ),
                    DropdownMenuItem(
                      value: 'km-KH-PisethNeural',
                      child: Text('km-KH-PisethNeural (Male)'),
                    ),
                  ],
                  onChanged: (v) {
                    if (v != null) setState(() => _selectedVoice = v);
                  },
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _textController,
                  maxLines: 4,
                  decoration: const InputDecoration(
                    labelText: 'Khmer / Multilingual Text (Sentence or Paragraph)',
                  ),
                ),
                const SizedBox(height: 12),
                if (capability.supportsSpeed)
                  _LabeledSlider(
                    label: 'Speed (${_speed.toStringAsFixed(2)}x)',
                    value: _speed,
                    min: 0.5,
                    max: 2.0,
                    onChanged: (v) => setState(() => _speed = v),
                  ),
                if (capability.supportsPitch)
                  _LabeledSlider(
                    label: 'Pitch (${_pitch >= 0 ? '+' : ''}${_pitch.round()} Hz)',
                    value: _pitch,
                    min: -20.0,
                    max: 20.0,
                    onChanged: (v) => setState(() => _pitch = v),
                  ),
                // Only expose emotion controls when supported by selected provider
                if (capability.supportsEmotion) ...[
                  const SizedBox(height: 8),
                  DropdownButtonFormField<String>(
                    value: capability.supportedEmotions.contains(_selectedEmotion)
                        ? _selectedEmotion
                        : capability.supportedEmotions.first,
                    decoration: const InputDecoration(labelText: 'Emotion'),
                    items: capability.supportedEmotions
                        .map((e) => DropdownMenuItem(value: e, child: Text(e)))
                        .toList(),
                    onChanged: (v) {
                      if (v != null) setState(() => _selectedEmotion = v);
                    },
                  ),
                  _LabeledSlider(
                    label:
                        'Emotion Intensity (${(_emotionIntensity * 100).round()}%)',
                    value: _emotionIntensity,
                    min: 0.2,
                    max: 2.0,
                    onChanged: (v) => setState(() => _emotionIntensity = v),
                  ),
                ] else
                  const Padding(
                    padding: EdgeInsets.only(top: 6),
                    child: Text(
                      'Note: Emotion styles are hidden because the active TTS provider/voice only supports neutral speaking style.',
                      style: TextStyle(
                          color: AppColors.textSecondary, fontSize: 11),
                    ),
                  ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    SegmentedButton<String>(
                      segments: const [
                        ButtonSegment(value: 'mp3', label: Text('MP3')),
                        ButtonSegment(value: 'wav', label: Text('WAV')),
                      ],
                      selected: {_outputFormat},
                      onSelectionChanged: (s) =>
                          setState(() => _outputFormat = s.first),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: GradientButton(
                        label: 'Preview & Export',
                        icon: Icons.volume_up_rounded,
                        onPressed: () {
                          // Wired to /api/dubbing/tts-preview in Phase 10
                        },
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),

          // Multi-Speaker Dubbing Cast
          const StudioSectionHeader(title: 'Multi-Speaker Dubbing Cast'),
          const SizedBox(height: 8),
          ...speakers.map(
            (sp) => Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: GradientCard(
                child: Row(
                  children: [
                    CircleAvatar(
                      backgroundColor: AppColors.primaryPurple.withValues(alpha: 0.2),
                      child: Icon(
                        sp.gender == 'Female' ? Icons.face_3 : Icons.face,
                        color: AppColors.primaryPurple,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(sp.speakerId,
                              style:
                                  const TextStyle(fontWeight: FontWeight.w700)),
                          Text(
                            '${sp.voiceName} • ${sp.speed}x',
                            style: const TextStyle(
                                color: AppColors.textSecondary, fontSize: 12),
                          ),
                        ],
                      ),
                    ),
                    IconButton(
                      tooltip: 'Preview Voice',
                      onPressed: () {},
                      icon: const Icon(Icons.play_circle_outline_rounded),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _LabeledSlider extends StatelessWidget {
  const _LabeledSlider({
    required this.label,
    required this.value,
    required this.min,
    required this.max,
    required this.onChanged,
  });

  final String label;
  final double value;
  final double min;
  final double max;
  final ValueChanged<double> onChanged;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: const TextStyle(fontSize: 12)),
        Slider(value: value, min: min, max: max, onChanged: onChanged),
      ],
    );
  }
}
