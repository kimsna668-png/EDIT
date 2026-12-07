import '../models/project_model.dart';
import '../services/api_client.dart';
import '../services/local_project_db.dart';

class ProjectRepository {
  ProjectRepository({
    required LocalProjectDb localDb,
    required ApiClient apiClient,
  })  : _localDb = localDb,
        _apiClient = apiClient;

  final LocalProjectDb _localDb;
  final ApiClient _apiClient;

  Future<List<StudioProject>> loadProjects() => _localDb.listProjects();

  Future<void> saveAndSync(StudioProject project) async {
    await _localDb.upsertProject(project);
    try {
      await _apiClient.dio.post(
        '/api/projects',
        data: {
          'title': project.title,
          'project_type': project.type.name,
          'source_language': project.sourceLanguage,
          'target_language': project.targetLanguage,
        },
      );
    } catch (_) {
      // Offline-first: local SQLite save succeeds even when backend is unreachable
    }
  }

  Future<void> deleteAndSync(String id) async {
    await _localDb.deleteProject(id);
    try {
      await _apiClient.dio.delete('/api/projects/$id');
    } catch (_) {
      // Ignore if offline or local-only project
    }
  }
}
