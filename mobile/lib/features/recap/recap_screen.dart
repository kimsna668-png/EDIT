import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/theme/app_theme.dart';
import '../../widgets/gradient_card.dart';

class RecapScreen extends ConsumerStatefulWidget {
  const RecapScreen({super.key});

  @override
  ConsumerState<RecapScreen> createState() => _RecapScreenState();
}

class _RecapScreenState extends ConsumerState<RecapScreen> {
  String _recapStyle = 'YouTube Movie Recap';
  String _targetLang = 'km';
  bool _preserveChronology = true;
  final _scriptController = TextEditingController();

  static const List<String> _styles = [
    'Short Summary',
    'Detailed Summary',
    'Cinematic Storytelling',
    'YouTube Movie Recap',
    'TikTok Shorts',
    'Episode Summary',
  ];

  @override
  void dispose() {
    _scriptController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Movie Recap AI')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          GradientCard(
            gradient: AppColors.heroGradient,
            child: const Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                StatusPill(
                  label: 'CHRONOLOGICAL CHUNK ENGINE',
                  color: AppColors.primaryPurple,
                ),
                SizedBox(height: 10),
                Text(
                  'Extract Dialogue, Scenes & Characters',
                  style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
                ),
                SizedBox(height: 4),
                Text(
                  'Analyzes long movies in chronological chunks without inventing events, translates narration into Khmer, and renders AI-narrated recap videos.',
                  style: TextStyle(color: AppColors.textSecondary, fontSize: 13),
                ),
              ],
            ),
          ),
          const SizedBox(height: 14),
          GradientCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Recap Configuration',
                  style: TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  value: _recapStyle,
                  decoration: const InputDecoration(labelText: 'Recap Style'),
                  items: _styles
                      .map((s) => DropdownMenuItem(value: s, child: Text(s)))
                      .toList(),
                  onChanged: (v) =>
                      setState(() => _recapStyle = v ?? _styles.first),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  value: _targetLang,
                  decoration:
                      const InputDecoration(labelText: 'Narration Language'),
                  items: const [
                    DropdownMenuItem(value: 'km', child: Text('Khmer (ខ្មែរ)')),
                    DropdownMenuItem(value: 'en', child: Text('English')),
                  ],
                  onChanged: (v) => setState(() => _targetLang = v ?? 'km'),
                ),
                const SizedBox(height: 8),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Strict Chronology Guard'),
                  subtitle: const Text(
                    'Prevent hallucinated or out-of-order plot events',
                    style: TextStyle(fontSize: 12),
                  ),
                  value: _preserveChronology,
                  onChanged: (v) => setState(() => _preserveChronology = v),
                ),
              ],
            ),
          ),
          const SizedBox(height: 14),
          GradientButton(
            label: 'Import Movie & Generate Recap',
            icon: Icons.auto_fix_high_rounded,
            onPressed: () {
              // Wired to /api/recap/start in Phase 14
            },
          ),
          const SizedBox(height: 18),
          const StudioSectionHeader(title: 'Generated Narration Script'),
          const SizedBox(height: 8),
          TextField(
            controller: _scriptController,
            maxLines: 8,
            decoration: const InputDecoration(
              hintText:
                  'Chronological movie recap narration (Khmer / English) will appear here for review before AI voice synthesis...',
            ),
          ),
        ],
      ),
    );
  }
}
