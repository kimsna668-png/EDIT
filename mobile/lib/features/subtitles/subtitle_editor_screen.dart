import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/theme/app_theme.dart';
import '../../models/subtitle_model.dart';
import '../../providers/studio_providers.dart';
import '../../widgets/gradient_card.dart';

class SubtitleEditorScreen extends ConsumerStatefulWidget {
  const SubtitleEditorScreen({super.key});

  @override
  ConsumerState<SubtitleEditorScreen> createState() =>
      _SubtitleEditorScreenState();
}

class _SubtitleEditorScreenState extends ConsumerState<SubtitleEditorScreen> {
  String _exportFormat = 'srt';
  bool _bilingual = true;

  void _showSearchReplaceDialog() {
    final findCtrl = TextEditingController();
    final replaceCtrl = TextEditingController();
    showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Search & Replace'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: findCtrl,
              decoration: const InputDecoration(labelText: 'Find text'),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: replaceCtrl,
              decoration: const InputDecoration(labelText: 'Replace with'),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            onPressed: () {
              ref
                  .read(subtitlesProvider.notifier)
                  .searchAndReplace(findCtrl.text, replaceCtrl.text);
              Navigator.pop(ctx);
            },
            child: const Text('Replace All'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final segments = ref.watch(subtitlesProvider);
    final speakers = ref.watch(speakersProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Subtitle Editor'),
        actions: [
          IconButton(
            tooltip: 'Search & Replace',
            onPressed: _showSearchReplaceDialog,
            icon: const Icon(Icons.find_replace_rounded),
          ),
          IconButton(
            tooltip: 'Import SRT/VTT/ASS/TXT',
            onPressed: () {
              // Wired to file picker in Phase 7
            },
            icon: const Icon(Icons.file_upload_outlined),
          ),
          IconButton(
            tooltip: 'Export Subtitles',
            onPressed: () {
              // Wired to subtitle exporter in Phase 7/15
            },
            icon: const Icon(Icons.download_rounded),
          ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
            child: GradientCard(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              child: Row(
                children: [
                  Expanded(
                    child: DropdownButton<String>(
                      value: _exportFormat,
                      isExpanded: true,
                      underline: const SizedBox.shrink(),
                      items: const [
                        DropdownMenuItem(value: 'srt', child: Text('SRT')),
                        DropdownMenuItem(value: 'vtt', child: Text('VTT')),
                        DropdownMenuItem(value: 'ass', child: Text('ASS')),
                        DropdownMenuItem(value: 'txt', child: Text('TXT')),
                      ],
                      onChanged: (v) =>
                          setState(() => _exportFormat = v ?? 'srt'),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Row(
                    children: [
                      const Text('Bilingual', style: TextStyle(fontSize: 12)),
                      Switch(
                        value: _bilingual,
                        onChanged: (v) => setState(() => _bilingual = v),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
          Expanded(
            child: segments.isEmpty
                ? const Center(
                    child: Padding(
                      padding: EdgeInsets.all(24),
                      child: Text(
                        'No subtitle segments loaded yet. Run Speech-to-Text or import an SRT/VTT/ASS/TXT file.',
                        textAlign: TextAlign.center,
                        style: TextStyle(color: AppColors.textSecondary),
                      ),
                    ),
                  )
                : ListView.separated(
                    padding: const EdgeInsets.all(16),
                    itemCount: segments.length,
                    separatorBuilder: (_, __) => const SizedBox(height: 10),
                    itemBuilder: (context, index) {
                      final seg = segments[index];
                      return _SubtitleSegmentCard(
                        segment: seg,
                        bilingual: _bilingual,
                        speakerIds: speakers.map((s) => s.speakerId).toList(),
                        onChanged: (updated) {
                          ref
                              .read(subtitlesProvider.notifier)
                              .updateSegment(seg.index, updated);
                        },
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }
}

class _SubtitleSegmentCard extends StatelessWidget {
  const _SubtitleSegmentCard({
    required this.segment,
    required this.bilingual,
    required this.speakerIds,
    required this.onChanged,
  });

  final SubtitleSegment segment;
  final bool bilingual;
  final List<String> speakerIds;
  final ValueChanged<SubtitleSegment> onChanged;

  @override
  Widget build(BuildContext context) {
    return GradientCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              StatusPill(
                label: '#${segment.index}',
                color: AppColors.primaryBlue,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  '${segment.startTime} --> ${segment.endTime}',
                  style: const TextStyle(
                    fontSize: 12,
                    color: AppColors.textSecondary,
                    fontFamily: 'monospace',
                  ),
                ),
              ),
              DropdownButton<String>(
                value: speakerIds.contains(segment.speaker)
                    ? segment.speaker
                    : speakerIds.first,
                underline: const SizedBox.shrink(),
                items: speakerIds
                    .map((s) => DropdownMenuItem(value: s, child: Text(s)))
                    .toList(),
                onChanged: (v) {
                  if (v != null) onChanged(segment.copyWith(speaker: v));
                },
              ),
            ],
          ),
          const SizedBox(height: 8),
          TextFormField(
            initialValue: segment.originalText,
            maxLines: 2,
            decoration: const InputDecoration(labelText: 'Original Subtitle'),
            onChanged: (v) => onChanged(segment.copyWith(originalText: v)),
          ),
          if (bilingual) ...[
            const SizedBox(height: 8),
            TextFormField(
              initialValue: segment.translatedText,
              maxLines: 2,
              decoration:
                  const InputDecoration(labelText: 'Translated (Khmer / Target)'),
              onChanged: (v) => onChanged(segment.copyWith(translatedText: v)),
            ),
          ],
        ],
      ),
    );
  }
}
