// Değerler mobile/.env dosyasından okunur (EXPO_PUBLIC_* değişkenleri build sırasında gömülür).
export const config = {
  apiBaseUrl: process.env.EXPO_PUBLIC_API_URL || 'http://10.0.2.2:5000',
  cognitoDomain: process.env.EXPO_PUBLIC_COGNITO_DOMAIN || '',
  cognitoClientId: process.env.EXPO_PUBLIC_COGNITO_CLIENT_ID || '',
  tokenKey: 'dental_ai_token',
  refreshTokenKey: 'dental_ai_refresh_token',
  idTokenKey: 'dental_ai_id_token',
  userKey: 'dental_ai_user',
};

export default config;
