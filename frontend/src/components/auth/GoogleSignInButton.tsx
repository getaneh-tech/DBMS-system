import { useEffect, useRef, useState } from 'react';
import { useGoogleSignInMutation } from '@/api/authApi';
import { Alert } from '@/components/ui/Alert';
import { useAppDispatch } from '@/hooks/storeHooks';
import { setSession } from '@/store/authSlice';
import type { AuthSessionPayload } from '@/types/auth';
import { extractApiErrorMessage } from '@/utils/errors';

const GIS_SCRIPT_URL = 'https://accounts.google.com/gsi/client';
const PLACEHOLDER_PREFIX = 'your-google-oauth-client-id';

function isConfiguredClientId(clientId: string | undefined): clientId is string {
  return Boolean(clientId && clientId.trim() !== '' && !clientId.startsWith(PLACEHOLDER_PREFIX));
}

function loadGoogleScript(): Promise<void> {
  return new Promise((resolve, reject) => {
    if (window.google?.accounts?.id) {
      resolve();
      return;
    }
    const existing = document.querySelector<HTMLScriptElement>(`script[src="${GIS_SCRIPT_URL}"]`);
    if (existing) {
      existing.addEventListener('load', () => resolve(), { once: true });
      existing.addEventListener('error', () => reject(new Error('Failed to load Google script.')), {
        once: true,
      });
      return;
    }
    const script = document.createElement('script');
    script.src = GIS_SCRIPT_URL;
    script.async = true;
    script.defer = true;
    script.onload = () => resolve();
    script.onerror = () => reject(new Error('Failed to load Google Identity Services.'));
    document.head.appendChild(script);
  });
}

interface GoogleSignInButtonProps {
  text?: 'signin_with' | 'signup_with' | 'continue_with' | 'signin';
  onSuccess?: (session: AuthSessionPayload) => void;
  onError?: (message: string) => void;
}

export function GoogleSignInButton({
  text = 'continue_with',
  onSuccess,
  onError,
}: GoogleSignInButtonProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [googleSignIn, { isLoading }] = useGoogleSignInMutation();
  const dispatch = useAppDispatch();

  const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID as string | undefined;
  const configured = isConfiguredClientId(clientId);

  useEffect(() => {
    if (!configured || !clientId) {
      return;
    }

    let cancelled = false;

    const init = async () => {
      try {
        await loadGoogleScript();
        if (cancelled || !containerRef.current || !window.google?.accounts?.id) {
          return;
        }
        window.google.accounts.id.initialize({
          client_id: clientId,
          callback: async (response) => {
            if (!response.credential) {
              onError?.('Google did not return an identity token.');
              return;
            }
            try {
              const result = await googleSignIn({ id_token: response.credential }).unwrap();
              dispatch(setSession(result.data));
              onSuccess?.(result.data);
            } catch (error) {
              onError?.(extractApiErrorMessage(error, 'Google Sign-In failed.'));
            }
          },
          auto_select: false,
          cancel_on_tap_outside: true,
        });
        containerRef.current.innerHTML = '';
        window.google.accounts.id.renderButton(containerRef.current, {
          theme: 'outline',
          size: 'large',
          text,
          shape: 'rectangular',
          width: 340,
        });
      } catch {
        if (!cancelled) {
          setLoadError('Google Sign-In is temporarily unavailable.');
        }
      }
    };

    void init();
    return () => {
      cancelled = true;
    };
  }, [clientId, configured, dispatch, googleSignIn, onError, onSuccess, text]);

  if (!configured) {
    return (
      <div className="rounded-lg border border-dashed border-border bg-muted/50 px-3.5 py-2.5 text-center text-xs text-muted-foreground">
        Google Sign-In is not configured. Set <code>VITE_GOOGLE_CLIENT_ID</code> to enable it.
      </div>
    );
  }

  return (
    <div className="flex flex-col items-center gap-2">
      {loadError && <Alert variant="warning">{loadError}</Alert>}
      <div
        ref={containerRef}
        aria-busy={isLoading}
        className="flex min-h-[40px] w-full justify-center"
      />
      {isLoading && <p className="text-xs text-muted-foreground">Verifying Google account...</p>}
    </div>
  );
}
