import type { FetchBaseQueryError } from '@reduxjs/toolkit/query';
import type { ApiErrorResponse } from '@/types/api';

function isApiErrorPayload(data: unknown): data is ApiErrorResponse {
  return (
    typeof data === 'object' &&
    data !== null &&
    'success' in data &&
    (data as { success?: unknown }).success === false &&
    'message' in data
  );
}

export function extractApiErrorMessage(error: unknown, fallback = 'Something went wrong.'): string {
  if (!error || typeof error !== 'object') {
    return fallback;
  }

  const fetchError = error as FetchBaseQueryError;
  if ('data' in fetchError && isApiErrorPayload(fetchError.data)) {
    const fieldErrors = fetchError.data.errors;
    if (fieldErrors && typeof fieldErrors === 'object') {
      const firstKey = Object.keys(fieldErrors)[0];
      const messages = firstKey ? fieldErrors[firstKey] : undefined;
      if (Array.isArray(messages) && messages.length > 0 && firstKey !== 'detail') {
        return messages[0];
      }
      if (firstKey === 'detail' && Array.isArray(messages) && messages.length > 0) {
        return messages[0];
      }
    }
    return fetchError.data.message || fallback;
  }

  if ('status' in fetchError && fetchError.status === 'FETCH_ERROR') {
    return 'Unable to reach the server. Please check your connection and try again.';
  }

  return fallback;
}
