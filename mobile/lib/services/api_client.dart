import 'package:dio/dio.dart';

import '../core/storage/secure_storage_service.dart';

class ApiClient {
  ApiClient({
    required String baseUrl,
    required SecureStorageService secureStorage,
  })  : _secureStorage = secureStorage,
        dio = Dio(
          BaseOptions(
            baseUrl: baseUrl,
            connectTimeout: const Duration(seconds: 15),
            receiveTimeout: const Duration(minutes: 5),
            sendTimeout: const Duration(minutes: 10),
          ),
        ) {
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final token = await _secureStorage.readJwtToken();
          if (token != null && token.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          handler.next(options);
        },
      ),
    );
  }

  final Dio dio;
  final SecureStorageService _secureStorage;

  void updateBaseUrl(String baseUrl) {
    dio.options.baseUrl = baseUrl;
  }
}
