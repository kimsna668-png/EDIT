import 'dart:io';

import 'package:dio/dio.dart';
import 'package:file_picker/file_picker.dart';
import 'package:image_picker/image_picker.dart';
import 'package:path/path.dart' as p;

import '../core/constants/app_constants.dart';
import '../models/project_model.dart';
import 'api_client.dart';

class PickedVideoFile {
  const PickedVideoFile({
    required this.filePath,
    required this.fileName,
    required this.sizeBytes,
  });

  final String filePath;
  final String fileName;
  final int sizeBytes;
}

class VideoUploadService {
  VideoUploadService(this._apiClient);

  final ApiClient _apiClient;
  final ImagePicker _imagePicker = ImagePicker();

  /// Pick a video via Android Storage Access Framework (supports MP4, MOV, MKV, AVI, WEBM).
  Future<PickedVideoFile?> pickFromStorage() async {
    final result = await FilePicker.platform.pickFiles(
      type: FileType.custom,
      allowedExtensions: AppConstants.supportedVideoExtensions,
      withData: false, // Never load large video bytes into RAM
    );
    final file = result?.files.singleOrNull;
    if (file == null || file.path == null) return null;
    final stat = await File(file.path!).stat();
    return PickedVideoFile(
      filePath: file.path!,
      fileName: p.basename(file.path!),
      sizeBytes: stat.size,
    );
  }

  /// Pick a video via Android Photo Picker / Gallery.
  Future<PickedVideoFile?> pickFromGallery() async {
    final xfile = await _imagePicker.pickVideo(source: ImageSource.gallery);
    if (xfile == null) return null;
    final stat = await File(xfile.path).stat();
    return PickedVideoFile(
      filePath: xfile.path,
      fileName: p.basename(xfile.path),
      sizeBytes: stat.size,
    );
  }

  /// Stream-upload a large video in 2 MB chunks with cancel and resume support.
  Future<Map<String, dynamic>> uploadVideoChunked({
    required PickedVideoFile video,
    required void Function(double progress) onProgress,
    required CancelToken cancelToken,
    String? resumeUploadId,
  }) async {
    final file = File(video.filePath);
    final totalSize = await file.length();
    const chunkSize = AppConstants.chunkSizeBytes;
    final totalChunks = (totalSize / chunkSize).ceil().clamp(1, 1000000);

    String uploadId;
    Set<int> alreadyUploaded = {};

    if (resumeUploadId != null) {
      uploadId = resumeUploadId;
      final statusRes = await _apiClient.dio.get<Map<String, dynamic>>(
        '/api/video/upload/$uploadId/status',
        cancelToken: cancelToken,
      );
      final list = (statusRes.data?['uploaded_chunks'] as List?) ?? const [];
      alreadyUploaded = list.map((e) => (e as num).toInt()).toSet();
    } else {
      final initRes = await _apiClient.dio.post<Map<String, dynamic>>(
        '/api/video/upload/init',
        data: {
          'filename': video.fileName,
          'total_size_bytes': totalSize,
          'total_chunks': totalChunks,
        },
        cancelToken: cancelToken,
      );
      uploadId = initRes.data!['upload_id'] as String;
    }

    final raf = await file.open(mode: FileMode.read);
    try {
      for (var idx = 0; idx < totalChunks; idx++) {
        if (cancelToken.isCancelled) {
          throw DioException.requestCancelled(
            requestOptions: RequestOptions(path: '/api/video/upload'),
            reason: 'Upload cancelled by user',
          );
        }
        if (alreadyUploaded.contains(idx)) {
          onProgress((idx + 1) / totalChunks);
          continue;
        }

        final offset = idx * chunkSize;
        final remaining = totalSize - offset;
        final length = remaining < chunkSize ? remaining : chunkSize;

        await raf.setPosition(offset);
        final bytes = await raf.read(length);

        var attempts = 0;
        while (true) {
          try {
            await _apiClient.dio.put<void>(
              '/api/video/upload/$uploadId/chunk/$idx',
              data: Stream.fromIterable([bytes]),
              options: Options(
                headers: {
                  Headers.contentLengthHeader: bytes.length,
                  Headers.contentTypeHeader: 'application/octet-stream',
                },
              ),
              cancelToken: cancelToken,
            );
            break;
          } catch (e) {
            attempts++;
            if (attempts >= AppConstants.maxUploadRetries ||
                cancelToken.isCancelled) {
              rethrow;
            }
            await Future<void>.delayed(Duration(seconds: attempts));
          }
        }
        onProgress((idx + 1) / totalChunks);
      }
    } finally {
      await raf.close();
    }

    final completeRes = await _apiClient.dio.post<Map<String, dynamic>>(
      '/api/video/upload/$uploadId/complete',
      cancelToken: cancelToken,
    );
    return completeRes.data ?? <String, dynamic>{};
  }

  VideoMetadataModel toMetadataModel(
    PickedVideoFile picked,
    Map<String, dynamic> serverMeta,
  ) {
    return VideoMetadataModel(
      fileName: picked.fileName,
      filePath: picked.filePath,
      fileSizeBytes: (serverMeta['size_bytes'] as int?) ?? picked.sizeBytes,
      durationSeconds:
          (serverMeta['duration_seconds'] as num?)?.toDouble() ?? 0.0,
      width: (serverMeta['width'] as int?) ?? 0,
      height: (serverMeta['height'] as int?) ?? 0,
      codec: (serverMeta['codec'] as String?) ?? '',
      thumbnailPath: serverMeta['thumbnail_url'] as String?,
    );
  }
}
