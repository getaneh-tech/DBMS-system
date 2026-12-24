/**
 * Validate post-authentication redirect paths to prevent open-redirect attacks
 * (including backslash/tab bypasses such as `/\evil.com` or `//evil.com`).
 */
export function getSafeRedirectPath(rawPath: string | undefined): string | null {
  if (!rawPath) {
    return null;
  }
  const trimmed = rawPath.trim();
  if (
    !trimmed.startsWith('/') ||
    trimmed.startsWith('//') ||
    trimmed.includes('\\') ||
    /[\t\r\n]/.test(trimmed)
  ) {
    return null;
  }
  return trimmed;
}
