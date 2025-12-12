// API URL configuration for isomorphic (client/server) rendering
// Client: Uses relative URLs (browser completes automatically)
// Server (SSR): Uses Kubernetes internal DNS

export const API_URL = typeof window !== 'undefined'
  ? '' // Client: relative paths work with Ingress
  : 'http://pong-backend:8000'; // Server: K8s internal DNS

export const WS_URL = typeof window !== 'undefined'
  ? `wss://${window.location.host}` // Client: same domain as page
  : 'wss://pong-backend:8000'; // Server: rarely used for WS

/**
 * Get full URL for static assets (avatars, media)
 * @param path - Path starting with / (e.g., /media/avatars/user.png)
 */
export const getAssetUrl = (path: string): string => {
  if (typeof window !== 'undefined') {
    return `/api${path}`;
  }
  return `http://pong-backend:8000${path}`;
};
