/**
 * AWS Cognito Configuration
 * Değerler .env (VITE_COGNITO_*) dosyasından okunur.
 */

const region = import.meta.env.VITE_COGNITO_REGION || 'eu-north-1';
const clientId = import.meta.env.VITE_COGNITO_CLIENT_ID || '';
// Örn: my-prefix.auth.eu-north-1.amazoncognito.com
const domain = import.meta.env.VITE_COGNITO_DOMAIN || '';

// Callback adresi uygulamanın çalıştığı domain'den türetilir
// (localhost, Vercel önizleme veya canlı domain fark etmez).
// Bu adresin Cognito app client'ında "Allowed callback URLs" listesinde olması gerekir.
const redirectUri = typeof window !== 'undefined'
  ? `${window.location.origin}/auth/callback`
  : 'http://localhost:5173/auth/callback';

export const cognitoOAuthConfig = {
  region,
  domain,
  clientId,
  redirectUri,
  responseType: 'code',
  scope: 'email openid profile',
};

// Google ile giriş için Cognito Hosted UI URL'i oluştur
export const getGoogleSignInUrl = () => {
  const { domain, clientId, redirectUri, responseType, scope } = cognitoOAuthConfig;
  return `https://${domain}/oauth2/authorize?identity_provider=Google&redirect_uri=${encodeURIComponent(redirectUri)}&response_type=${responseType}&client_id=${clientId}&scope=${encodeURIComponent(scope)}`;
};
