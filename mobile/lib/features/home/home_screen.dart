import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/theme/app_theme.dart';
import '../../models/project_model.dart';
import '../../providers/studio_providers.dart';
import '../../routing/app_router.dart';
import '../../widgets/gradient_card.dart';

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final projects = ref.watch(projectsProvider);
    final activeQueue = projects
        .where((p) =>
            p.status == ProjectStatus.uploading ||
            p.status == ProjectStatus.processing)
        .toList();

    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            Container(
              width: 34,
              height: 34,
              decoration: BoxDecoration(
                gradient: AppColors.primaryGradient,
                borderRadius: BorderRadius.circular(10),
              ),
              child: const Icon(Icons.auto_awesome, color: Colors.white, size: 20),
            ),
            const SizedBox(width: 10),
            const Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'KIKSMA AI',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800),
                ),
                Text(
                  'VIDEO STUDIO MOBILE',
                  style: TextStyle(
                    fontSize: 10,
                    letterSpacing: 1.1,
                    color: AppColors.textSecondary,
                  ),
                ),
              ],
            ),
          ],
        ),
        actions: [
          IconButton(
            tooltip: 'Subtitle Editor',
            onPressed: () => context.push(AppRoutes.subtitleEditor),
            icon: const Icon(Icons.subtitles_outlined),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // Welcome Dashboard Banner
          GradientCard(
            gradient: AppColors.heroGradient,
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const StatusPill(
                  label: 'PRODUCTION STUDIO',
                  color: AppColors.accentCyan,
                ),
                const SizedBox(height: 12),
                Text(
                  'AI Video Translation, Dubbing & Movie Recap',
                  style: Theme.of(context).textTheme.titleLarge?.copyWith(
                        fontWeight: FontWeight.w800,
                      ),
                ),
                const SizedBox(height: 6),
                const Text(
                  'Khmer Natural TTS, multi-speaker dubbing, BGM preservation, and chronological movie recaps.',
                  style: TextStyle(color: AppColors.textSecondary, fontSize: 13),
                ),
                const SizedBox(height: 16),
                GradientButton(
                  label: 'Start New Project',
                  icon: Icons.add_circle_outline_rounded,
                  onPressed: () {
                    final created = ref.read(projectsProvider.notifier).createProject(
                          title: 'Studio Project ${projects.length + 1}',
                          type: ProjectType.translation,
                        );
                    ref.read(activeProjectIdProvider.notifier).state = created.id;
                    context.go(AppRoutes.translate);
                  },
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),

          // Quick Shortcuts
          const StudioSectionHeader(title: 'Quick Studio Shortcuts'),
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                child: GradientCard(
                  onTap: () => context.go(AppRoutes.translate),
                  child: const Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(Icons.translate_rounded,
                          color: AppColors.primaryBlue, size: 28),
                      SizedBox(height: 10),
                      Text(
                        'Video Translator',
                        style: TextStyle(
                            fontWeight: FontWeight.w700, fontSize: 15),
                      ),
                      SizedBox(height: 4),
                      Text(
                        '14-step AI dubbing & SRT',
                        style: TextStyle(
                            color: AppColors.textSecondary, fontSize: 12),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: GradientCard(
                  onTap: () => context.go(AppRoutes.recap),
                  child: const Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(Icons.movie_filter_rounded,
                          color: AppColors.primaryPurple, size: 28),
                      SizedBox(height: 10),
                      Text(
                        'Movie Recap AI',
                        style: TextStyle(
                            fontWeight: FontWeight.w700, fontSize: 15),
                      ),
                      SizedBox(height: 4),
                      Text(
                        'YouTube, TikTok & Story',
                        style: TextStyle(
                            color: AppColors.textSecondary, fontSize: 12),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 20),

          // Processing Queue
          StudioSectionHeader(
            title: 'Processing Queue (${activeQueue.length})',
          ),
          const SizedBox(height: 8),
          if (activeQueue.isEmpty)
            const GradientCard(
              child: Row(
                children: [
                  Icon(Icons.hourglass_empty_rounded,
                      color: AppColors.textSecondary),
                  SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      'No active background tasks. Start a translation or recap to track real-time WebSocket progress.',
                      style: TextStyle(
                          color: AppColors.textSecondary, fontSize: 13),
                    ),
                  ),
                ],
              ),
            )
          else
            ...activeQueue.map(
              (p) => Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: GradientCard(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text(p.title,
                              style:
                                  const TextStyle(fontWeight: FontWeight.w600)),
                          StatusPill(
                            label: '${(p.progress * 100).round()}%',
                            color: AppColors.primaryPurple,
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      LinearProgressIndicator(value: p.progress),
                      const SizedBox(height: 6),
                      Text(
                        p.currentStage,
                        style: const TextStyle(
                            color: AppColors.textSecondary, fontSize: 12),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          const SizedBox(height: 20),

          // Recent Projects
          StudioSectionHeader(
            title: 'Recent Projects',
            actionLabel: 'View All',
            onAction: () => context.go(AppRoutes.projects),
          ),
          const SizedBox(height: 8),
          if (projects.isEmpty)
            const GradientCard(
              child: Text(
                'No projects yet. Tap "Start New Project" above to begin.',
                style: TextStyle(color: AppColors.textSecondary, fontSize: 13),
              ),
            )
          else
            ...projects.take(4).map(
                  (p) => Padding(
                    padding: const EdgeInsets.only(bottom: 8),
                    child: GradientCard(
                      onTap: () {
                        ref.read(activeProjectIdProvider.notifier).state = p.id;
                        context.go(p.type == ProjectType.recap
                            ? AppRoutes.recap
                            : AppRoutes.translate);
                      },
                      child: Row(
                        children: [
                          const Icon(Icons.video_file_rounded,
                              color: AppColors.primaryBlue),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(p.title,
                                    style: const TextStyle(
                                        fontWeight: FontWeight.w600)),
                                Text(
                                  '${p.sourceLanguage.toUpperCase()} -> ${p.targetLanguage.toUpperCase()} • ${p.currentStage}',
                                  style: const TextStyle(
                                      color: AppColors.textSecondary,
                                      fontSize: 12),
                                ),
                              ],
                            ),
                          ),
                          StatusPill(
                            label: p.status.name.toUpperCase(),
                            color: p.status == ProjectStatus.completed
                                ? AppColors.success
                                : AppColors.primaryBlue,
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
          const SizedBox(height: 20),

          // Storage Information
          const StudioSectionHeader(title: 'Storage & Processing Mode'),
          const SizedBox(height: 8),
          GradientCard(
            child: Row(
              children: [
                const Icon(Icons.sd_storage_outlined,
                    color: AppColors.accentCyan),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Chunked Streaming Upload Enabled',
                        style: TextStyle(fontWeight: FontWeight.w600),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        'Projects stored: ${projects.length} • Max chunk: 2 MB (RAM-safe)',
                        style: const TextStyle(
                            color: AppColors.textSecondary, fontSize: 12),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
