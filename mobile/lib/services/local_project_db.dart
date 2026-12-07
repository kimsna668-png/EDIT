import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';

import '../models/project_model.dart';

class LocalProjectDb {
  Database? _db;

  Future<Database> get database async {
    if (_db != null) return _db!;
    final dbPath = await getDatabasesPath();
    _db = await openDatabase(
      p.join(dbPath, 'kiksma_studio.db'),
      version: 1,
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE projects (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            type TEXT NOT NULL,
            status TEXT NOT NULL,
            source_language TEXT NOT NULL,
            target_language TEXT NOT NULL,
            progress REAL NOT NULL,
            current_stage TEXT NOT NULL,
            video_path TEXT,
            video_name TEXT,
            video_size INTEGER,
            output_video_url TEXT,
            output_srt_url TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
          )
        ''');
      },
    );
    return _db!;
  }

  Future<void> upsertProject(StudioProject project) async {
    final db = await database;
    await db.insert(
      'projects',
      {
        'id': project.id,
        'title': project.title,
        'type': project.type.name,
        'status': project.status.name,
        'source_language': project.sourceLanguage,
        'target_language': project.targetLanguage,
        'progress': project.progress,
        'current_stage': project.currentStage,
        'video_path': project.video?.filePath,
        'video_name': project.video?.fileName,
        'video_size': project.video?.fileSizeBytes,
        'output_video_url': project.outputVideoUrl,
        'output_srt_url': project.outputSrtUrl,
        'created_at': project.createdAt.toIso8601String(),
        'updated_at': project.updatedAt.toIso8601String(),
      },
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  Future<List<StudioProject>> listProjects() async {
    final db = await database;
    final rows = await db.query('projects', orderBy: 'updated_at DESC');
    return rows.map((row) {
      final type = ProjectType.values.firstWhere(
        (e) => e.name == row['type'],
        orElse: () => ProjectType.translation,
      );
      final status = ProjectStatus.values.firstWhere(
        (e) => e.name == row['status'],
        orElse: () => ProjectStatus.draft,
      );
      final videoPath = row['video_path'] as String?;
      return StudioProject(
        id: row['id'] as String,
        title: row['title'] as String,
        type: type,
        status: status,
        sourceLanguage: row['source_language'] as String,
        targetLanguage: row['target_language'] as String,
        progress: (row['progress'] as num).toDouble(),
        currentStage: row['current_stage'] as String,
        video: videoPath == null
            ? null
            : VideoMetadataModel(
                fileName: (row['video_name'] as String?) ?? 'video.mp4',
                filePath: videoPath,
                fileSizeBytes: (row['video_size'] as int?) ?? 0,
              ),
        outputVideoUrl: row['output_video_url'] as String?,
        outputSrtUrl: row['output_srt_url'] as String?,
        createdAt: DateTime.parse(row['created_at'] as String),
        updatedAt: DateTime.parse(row['updated_at'] as String),
      );
    }).toList();
  }

  Future<void> deleteProject(String id) async {
    final db = await database;
    await db.delete('projects', where: 'id = ?', whereArgs: [id]);
  }
}
