import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/theme/app_theme.dart';
import '../../models/settings_model.dart';
import '../../providers/studio_providers.dart';
import '../../widgets/gradient_card.dart';

class SettingsScreen extends ConsumerStatefulWidget {
  const SettingsScreen({super.key});

  @override
  ConsumerState<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends ConsumerState<SettingsScreen> {
  late TextEditingController _apiUrlCtrl;
  final _apiKeyCtrl = TextEditingController();
  final _aiKeyCtrl = TextEditingController();

  @override
  void initState() {
    super.initState();
    _apiUrlCtrl = TextEditingController(
      text: ref.read(settingsProvider).apiBaseUrl,
    );
    _loadSecureKeys();
  }

  Future<void> _loadSecureKeys() async {
    final storage = ref.read(secureStorageProvider);
    final apiKey = await storage.readApiKey();
    final aiKey = await storage.readAiProviderKey();
    if (!mounted) return;
    if (apiKey != null) _apiKeyCtrl.text = apiKey;
    if (aiKey != null) _aiKeyCtrl.text = aiKey;
  }

  @override
  void dispose() {
    _apiUrlCtrl.dispose();
    _apiKeyCtrl.dispose();
    _aiKeyCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final settings = ref.watch(settingsProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Settings')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          GradientCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Backend & Secure Credentials (Android Keystore)',
                  style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _apiUrlCtrl,
                  decoration: const InputDecoration(
                    labelText: 'FastAPI Backend URL',
                    hintText: 'http://10.0.2.2:8000',
                  ),
                  onChanged: (v) => ref
                      .read(settingsProvider.notifier)
                      .update((s) => s.copyWith(apiBaseUrl: v.trim())),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: _apiKeyCtrl,
                  obscureText: true,
                  decoration: const InputDecoration(
                    labelText: 'Backend API Key / Token',
                  ),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: _aiKeyCtrl,
                  obscureText: true,
                  decoration: const InputDecoration(
                    labelText: 'AI Provider Key (OpenAI / Gemini / Azure)',
                  ),
                ),
                const SizedBox(height: 12),
                GradientButton(
                  label: 'Save Keys to Android Keystore',
                  icon: Icons.lock_outline_rounded,
                  onPressed: () async {
                    final storage = ref.read(secureStorageProvider);
                    await storage.saveApiKey(_apiKeyCtrl.text.trim());
                    await storage.saveAiProviderKey(_aiKeyCtrl.text.trim());
                    if (!context.mounted) return;
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(
                        content: Text('Credentials saved securely in Keystore.'),
                      ),
                    );
                  },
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
                  'AI & Voice Defaults',
                  style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  value: settings.ttsProvider,
                  decoration: const InputDecoration(labelText: 'TTS Provider'),
                  items: kTtsProviders
                      .map((p) =>
                          DropdownMenuItem(value: p.id, child: Text(p.name)))
                      .toList(),
                  onChanged: (v) {
                    if (v != null) {
                      ref
                          .read(settingsProvider.notifier)
                          .update((s) => s.copyWith(ttsProvider: v));
                    }
                  },
                ),
                const SizedBox(height: 10),
                DropdownButtonFormField<String>(
                  value: settings.videoQuality,
                  decoration:
                      const InputDecoration(labelText: 'Default Video Quality'),
                  items: const [
                    DropdownMenuItem(value: '480p', child: Text('480p')),
                    DropdownMenuItem(value: '720p', child: Text('720p HD')),
                    DropdownMenuItem(value: '1080p', child: Text('1080p FHD')),
                    DropdownMenuItem(value: '4K', child: Text('4K UHD')),
                  ],
                  onChanged: (v) {
                    if (v != null) {
                      ref
                          .read(settingsProvider.notifier)
                          .update((s) => s.copyWith(videoQuality: v));
                    }
                  },
                ),
                const SizedBox(height: 10),
                DropdownButtonFormField<String>(
                  value: settings.uiLocale,
                  decoration: const InputDecoration(labelText: 'UI Language'),
                  items: const [
                    DropdownMenuItem(value: 'en', child: Text('English')),
                    DropdownMenuItem(
                        value: 'km', child: Text('Khmer (ភាសាខ្មែរ)')),
                  ],
                  onChanged: (v) {
                    if (v != null) {
                      ref
                          .read(settingsProvider.notifier)
                          .update((s) => s.copyWith(uiLocale: v));
                    }
                  },
                ),
                const SizedBox(height: 8),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Prefer Remote GPU / Cloud Processing'),
                  subtitle: const Text(
                    'Offload Faster-Whisper, Diarization & Demucs to FastAPI backend',
                    style: TextStyle(fontSize: 12, color: AppColors.textSecondary),
                  ),
                  value: settings.preferCloudGpu,
                  onChanged: (v) => ref
                      .read(settingsProvider.notifier)
                      .update((s) => s.copyWith(preferCloudGpu: v)),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
