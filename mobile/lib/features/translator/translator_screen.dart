import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/theme/app_theme.dart';
import '../../models/project_model.dart';
import '../../providers/studio_providers.dart';
import '../../routing/app_router.dart';
import '../../widgets/gradient_card.dart';
import '../../widgets/pipeline_stepper.dart';

class TranslatorScreen extends ConsumerStatefulWidget {
  const TranslatorScreen({super.key});

  @override
  ConsumerState<TranslatorScreen> createState() => _TranslatorScreenState();
}

class _TranslatorScreenState extends ConsumerState<TranslatorScreen> {
  String _sourceLang = 'auto';
  String _targetLang = 'km';
  AudioMixMode _audioMode = AudioMixMode.preserveBgmReplaceDialogue;
  double _originalVolume = 0.0;
  double _bgmVolume = 0.85;
  double _dubVolume = 1.0;
  int _currentStep = 0;

  @override
  Widget build(BuildContext context) {
    final activeProject = ref.watch(activeProjectProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('AI Video Translator'),
        actions: [
          IconButton(
            tooltip: 'Edit Subtitles',
            onPressed: () => context.push(AppRoutes.subtitleEditor),
            icon: const Icon(Icons.subtitles_outlined),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // Step 1 & 2: Video Selection
          GradientCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      '1. Source Video',
                      style:
                          TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
                    ),
                    StatusPill(
                      label: activeProject?.video != null ? 'SELECTED' : 'REQUIRED',
                      color: activeProject?.video != null
                          ? AppColors.success
                          : AppColors.warning,
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Text(
                  activeProject?.video != null
                      ? '${activeProject!.video!.fileName} (${activeProject.video!.formattedSize} • ${activeProject.video!.resolutionLabel})'
                      : 'Supports MP4, MOV, MKV, AVI, WEBM via Android Photo Picker / SAF (chunked upload, zero full-file RAM load).',
                  style: const TextStyle(
                      color: AppColors.textSecondary, fontSize: 13),
                ),
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  onPressed: () {
                    // Wired to real FilePicker / SAF in Phase 6
                    setState(() => _currentStep = 1);
                  },
                  icon: const Icon(Icons.video_library_outlined),
                  label: const Text('Select Video from Storage'),
                ),
              ],
            ),
          ),
          const SizedBox(height: 14),

          // Language & Audio Mode
          GradientCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  '2. Languages & Audio Mixing',
                  style: TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        value: _sourceLang,
                        decoration: const InputDecoration(
                            labelText: 'Original Language'),
                        items: const [
                          DropdownMenuItem(
                              value: 'auto', child: Text('Auto Detect')),
                          DropdownMenuItem(value: 'en', child: Text('English')),
                          DropdownMenuItem(value: 'zh', child: Text('Chinese')),
                          DropdownMenuItem(value: 'th', child: Text('Thai')),
                          DropdownMenuItem(value: 'ja', child: Text('Japanese')),
                          DropdownMenuItem(value: 'ko', child: Text('Korean')),
                        ],
                        onChanged: (v) =>
                            setState(() => _sourceLang = v ?? 'auto'),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        value: _targetLang,
                        decoration:
                            const InputDecoration(labelText: 'Target Language'),
                        items: const [
                          DropdownMenuItem(
                              value: 'km', child: Text('Khmer (ខ្មែរ)')),
                          DropdownMenuItem(value: 'en', child: Text('English')),
                          DropdownMenuItem(value: 'th', child: Text('Thai')),
                          DropdownMenuItem(
                              value: 'vi', child: Text('Vietnamese')),
                        ],
                        onChanged: (v) =>
                            setState(() => _targetLang = v ?? 'km'),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                DropdownButtonFormField<AudioMixMode>(
                  value: _audioMode,
                  decoration: const InputDecoration(labelText: 'Audio Mode'),
                  items: const [
                    DropdownMenuItem(
                      value: AudioMixMode.muteOriginalUseDub,
                      child: Text('Mode A: Mute Original, Use AI Dubbing'),
                    ),
                    DropdownMenuItem(
                      value: AudioMixMode.preserveBgmReplaceDialogue,
                      child: Text('Mode B: Preserve BGM/SFX (Source Separation)'),
                    ),
                    DropdownMenuItem(
                      value: AudioMixMode.mixOriginalAndDub,
                      child: Text('Mode C: Mix Original + Translated Voice'),
                    ),
                  ],
                  onChanged: (v) {
                    if (v != null) setState(() => _audioMode = v);
                  },
                ),
                const SizedBox(height: 12),
                _VolumeSlider(
                  label: 'Original Audio',
                  value: _originalVolume,
                  onChanged: (v) => setState(() => _originalVolume = v),
                ),
                _VolumeSlider(
                  label: 'Background Music / SFX',
                  value: _bgmVolume,
                  onChanged: (v) => setState(() => _bgmVolume = v),
                ),
                _VolumeSlider(
                  label: 'AI Dubbing Voice',
                  value: _dubVolume,
                  onChanged: (v) => setState(() => _dubVolume = v),
                ),
              ],
            ),
          ),
          const SizedBox(height: 14),

          GradientButton(
            label: 'Start 14-Step AI Translation',
            icon: Icons.play_arrow_rounded,
            onPressed: () {
              // Wired to FastAPI backend pipeline in Phase 4-15
              setState(() => _currentStep = 2);
            },
          ),
          const SizedBox(height: 18),

          const StudioSectionHeader(title: '14-Step Processing Pipeline'),
          const SizedBox(height: 8),
          PipelineStepper(currentStep: _currentStep),
        ],
      ),
    );
  }
}

class _VolumeSlider extends StatelessWidget {
  const _VolumeSlider({
    required this.label,
    required this.value,
    required this.onChanged,
  });

  final String label;
  final double value;
  final ValueChanged<double> onChanged;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        SizedBox(
          width: 150,
          child: Text(label, style: const TextStyle(fontSize: 12)),
        ),
        Expanded(
          child: Slider(
            value: value,
            min: 0.0,
            max: 1.5,
            onChanged: onChanged,
          ),
        ),
        SizedBox(
          width: 40,
          child: Text('${(value * 100).round()}%',
              style: const TextStyle(fontSize: 11)),
        ),
      ],
    );
  }
}
