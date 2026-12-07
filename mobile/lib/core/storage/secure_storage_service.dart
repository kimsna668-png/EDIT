import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Android Keystore-backed secure credential storage for API keys and JWT tokens.
class SecureStorageService {
  SecureStorageService({FlutterSecureStorage? storage})
      : _storage = storage ??
            const FlutterSecureStorage(
              aOptions: AndroidOptions(
                encryptedSharedPreferences: true,
              ),
            );

  final FlutterSecureStorage _storage;

  static const _apiKeyKey = 'kiksma_api_key';
  static const _jwtTokenKey = 'kiksma_jwt_token';
  static const _aiProviderKeyKey = 'kiksma_ai_provider_key';

  Future<void> saveApiKey(String value) => _storage.write(key: _apiKeyKey, value: value);
  Future<String?> readApiKey() => _storage.read(key: _apiKeyKey);

  Future<void> saveJwtToken(String value) => _storage.write(key: _jwtTokenKey, value: value);
  Future<String?> readJwtToken() => _storage.read(key: _jwtTokenKey);
  Future<void> clearJwtToken() => _storage.delete(key: _jwtTokenKey);

  Future<void> saveAiProviderKey(String value) =>
      _storage.write(key: _aiProviderKeyKey, value: value);
  Future<String?> readAiProviderKey() => _storage.read(key: _aiProviderKeyKey);

  Future<void> clearAll() => _storage.deleteAll();
}
