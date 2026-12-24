let cachedCsrfToken: string | null = null;

export function getCookie(name: string): string | null {
  if (typeof document === 'undefined') {
    return null;
  }
  const encodedName = `${encodeURIComponent(name)}=`;
  const parts = document.cookie.split(';');
  for (const part of parts) {
    const trimmed = part.trim();
    if (trimmed.startsWith(encodedName)) {
      return decodeURIComponent(trimmed.slice(encodedName.length));
    }
  }
  return null;
}

export function setCsrfTokenCache(token: string | null): void {
  cachedCsrfToken = token;
}

/**
 * Retrieve the CSRF token from the in-memory cache populated by GET /auth/csrf/
 * (reliable across cross-origin ports such as :8080 -> :8000), falling back to the
 * `csrftoken` cookie when available.
 */
export function getCsrfToken(): string | null {
  return cachedCsrfToken || getCookie('csrftoken');
}
