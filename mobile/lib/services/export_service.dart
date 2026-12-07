import 'package:dio/dio.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';
import 'package:share_plus/share_plus.dart';

import 'api_client.dart';

class ExportService {
  ExportService(this._apiClient);

  final ApiClient _apiClient;

  /// Stream-download an MP4 or SRT artifact to device storage with cancel & progress.
  Future<String> downloadArtifact({
    required String artifactId,
    required String fileName,
    required void Function(double progress) onProgress,
    required CancelToken cancelToken,
    String? customDirectory,
  }) async {
    final dir = customDirectory ?? (await getApplicationDocumentsDirectory()).path;
    final targetPath = p.join(dir, fileName);

    await _apiClient.dio.download(
      '/api/download/$artifactId',
      targetPath,
      cancelToken: cancelToken,
      onReceiveProgress: (received, total) {
        if (total > 0) {
          onProgress(received / total);
        }
      },
    );
    return targetPath;
  }

  Future<void> shareFile(String filePath, {String? text}) async {
    await Share.shareXFiles([XFile(filePath)], text: text);
  }
}
