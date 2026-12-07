import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/theme/app_theme.dart';
import '../../models/project_model.dart';
import '../../providers/studio_providers.dart';
import '../../routing/app_router.dart';
import '../../widgets/gradient_card.dart';

class ProjectsScreen extends ConsumerWidget {
  const ProjectsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final projects = ref.watch(projectsProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Projects'),
        actions: [
          IconButton(
            tooltip: 'New Project',
            onPressed: () {
              final created = ref.read(projectsProvider.notifier).createProject(
                    title: 'Project ${projects.length + 1}',
                    type: ProjectType.translation,
                  );
              ref.read(activeProjectIdProvider.notifier).state = created.id;
            },
            icon: const Icon(Icons.add_rounded),
          ),
        ],
      ),
      body: projects.isEmpty
          ? const Center(
              child: Padding(
                padding: EdgeInsets.all(24),
                child: Text(
                  'No projects saved yet. Create a translation or movie recap project to manage and resume tasks here.',
                  textAlign: TextAlign.center,
                  style: TextStyle(color: AppColors.textSecondary),
                ),
              ),
            )
          : ListView.separated(
              padding: const EdgeInsets.all(16),
              itemCount: projects.length,
              separatorBuilder: (_, __) => const SizedBox(height: 10),
              itemBuilder: (context, index) {
                final project = projects[index];
                return GradientCard(
                  onTap: () {
                    ref.read(activeProjectIdProvider.notifier).state =
                        project.id;
                    context.go(project.type == ProjectType.recap
                        ? AppRoutes.recap
                        : AppRoutes.translate);
                  },
                  child: Row(
                    children: [
                      Container(
                        width: 48,
                        height: 48,
                        decoration: BoxDecoration(
                          gradient: AppColors.primaryGradient,
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: Icon(
                          project.type == ProjectType.recap
                              ? Icons.movie_filter_rounded
                              : Icons.translate_rounded,
                          color: Colors.white,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(project.title,
                                style: const TextStyle(
                                    fontWeight: FontWeight.w700, fontSize: 15)),
                            const SizedBox(height: 2),
                            Text(
                              '${project.status.name.toUpperCase()} • ${project.currentStage}',
                              style: const TextStyle(
                                  color: AppColors.textSecondary, fontSize: 12),
                            ),
                          ],
                        ),
                      ),
                      PopupMenuButton<String>(
                        onSelected: (value) {
                          if (value == 'delete') {
                            ref
                                .read(projectsProvider.notifier)
                                .deleteProject(project.id);
                          } else if (value == 'rename') {
                            _showRenameDialog(context, ref, project);
                          }
                        },
                        itemBuilder: (ctx) => const [
                          PopupMenuItem(value: 'rename', child: Text('Rename')),
                          PopupMenuItem(value: 'delete', child: Text('Delete')),
                        ],
                      ),
                    ],
                  ),
                );
              },
            ),
    );
  }

  void _showRenameDialog(
    BuildContext context,
    WidgetRef ref,
    StudioProject project,
  ) {
    final ctrl = TextEditingController(text: project.title);
    showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Rename Project'),
        content: TextField(
          controller: ctrl,
          decoration: const InputDecoration(labelText: 'Project Name'),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            onPressed: () {
              ref
                  .read(projectsProvider.notifier)
                  .renameProject(project.id, ctrl.text.trim());
              Navigator.pop(ctx);
            },
            child: const Text('Save'),
          ),
        ],
      ),
    );
  }
}
