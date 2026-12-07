import 'package:flutter/material.dart';

import '../core/theme/app_theme.dart';

class PipelineStepItem {
  const PipelineStepItem({
    required this.stepNumber,
    required this.title,
  });

  final int stepNumber;
  final String title;
}

const List<PipelineStepItem> kTranslationPipelineSteps = [
  PipelineStepItem(stepNumber: 1, title: 'Select Video'),
  PipelineStepItem(stepNumber: 2, title: 'Upload / Process Video'),
  PipelineStepItem(stepNumber: 3, title: 'Detect Original Language'),
  PipelineStepItem(stepNumber: 4, title: 'Extract Audio'),
  PipelineStepItem(stepNumber: 5, title: 'Speech-to-Text (Faster-Whisper)'),
  PipelineStepItem(stepNumber: 6, title: 'Generate Original SRT'),
  PipelineStepItem(stepNumber: 7, title: 'Detect Multiple Speakers'),
  PipelineStepItem(stepNumber: 8, title: 'Translate Subtitles'),
  PipelineStepItem(stepNumber: 9, title: 'Assign Speaker Voices'),
  PipelineStepItem(stepNumber: 10, title: 'Generate AI Dubbing'),
  PipelineStepItem(stepNumber: 11, title: 'Synchronize Generated Audio'),
  PipelineStepItem(stepNumber: 12, title: 'Mix Background Music'),
  PipelineStepItem(stepNumber: 13, title: 'Render Translated Video'),
  PipelineStepItem(stepNumber: 14, title: 'Download Final MP4 & SRT'),
];

class PipelineStepper extends StatelessWidget {
  const PipelineStepper({
    super.key,
    required this.currentStep,
    this.hasError = false,
  });

  final int currentStep; // 1..14, 0 = not started
  final bool hasError;

  @override
  Widget build(BuildContext context) {
    return ListView.separated(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      itemCount: kTranslationPipelineSteps.length,
      separatorBuilder: (_, __) => const SizedBox(height: 6),
      itemBuilder: (context, index) {
        final step = kTranslationPipelineSteps[index];
        final isDone = currentStep > step.stepNumber;
        final isActive = currentStep == step.stepNumber;

        Color badgeColor = AppColors.bgElevated;
        IconData icon = Icons.circle_outlined;
        if (isDone) {
          badgeColor = AppColors.success;
          icon = Icons.check_circle_rounded;
        } else if (isActive) {
          badgeColor = hasError ? AppColors.error : AppColors.primaryPurple;
          icon = hasError ? Icons.error_rounded : Icons.sync_rounded;
        }

        return Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
          decoration: BoxDecoration(
            color: isActive
                ? AppColors.primaryPurple.withValues(alpha: 0.14)
                : AppColors.bgSurface,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(
              color: isActive ? AppColors.primaryPurple : AppColors.borderSubtle,
            ),
          ),
          child: Row(
            children: [
              Icon(icon, size: 18, color: badgeColor),
              const SizedBox(width: 10),
              Text(
                'STEP ${step.stepNumber}: ',
                style: const TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w700,
                  color: AppColors.textSecondary,
                ),
              ),
              Expanded(
                child: Text(
                  step.title,
                  style: TextStyle(
                    fontSize: 13,
                    fontWeight: isActive ? FontWeight.w600 : FontWeight.w400,
                    color: AppColors.textPrimary,
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
