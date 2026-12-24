import { useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { LuMailCheck } from 'react-icons/lu';
import { useVerifyEmailMutation } from '@/api/authApi';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { extractApiErrorMessage } from '@/utils/errors';

type VerifyStatus = 'idle' | 'verifying' | 'success' | 'error';

export function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token')?.trim() ?? '';
  const hasTriggeredRef = useRef(false);
  const [status, setStatus] = useState<VerifyStatus>(token ? 'verifying' : 'error');
  const [message, setMessage] = useState<string>(
    token ? 'Verifying your email address...' : 'Verification token is missing.',
  );
  const [verifyEmail] = useVerifyEmailMutation();

  useEffect(() => {
    if (!token || hasTriggeredRef.current) {
      return;
    }
    hasTriggeredRef.current = true;

    const run = async () => {
      try {
        const response = await verifyEmail({ token }).unwrap();
        setStatus('success');
        setMessage(response.message || 'Email address verified successfully.');
      } catch (error) {
        setStatus('error');
        setMessage(
          extractApiErrorMessage(error, 'Email verification link is invalid or has expired.'),
        );
      }
    };

    void run();
  }, [token, verifyEmail]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4 py-12">
      <Card className="w-full max-w-md p-6 text-center sm:p-8">
        <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-accent text-primary">
          <LuMailCheck className="h-6 w-6" aria-hidden="true" />
        </div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">Email Verification</h1>

        <div className="mt-4">
          {status === 'verifying' && (
            <div role="status" className="flex flex-col items-center gap-3 py-4">
              <span
                className="h-8 w-8 animate-spin rounded-full border-4 border-primary/25 border-t-primary"
                aria-hidden="true"
              />
              <p className="text-sm text-muted-foreground">{message}</p>
            </div>
          )}
          {status === 'success' && <Alert variant="success">{message}</Alert>}
          {status === 'error' && <Alert variant="error">{message}</Alert>}
        </div>

        <div className="mt-6 flex justify-center gap-3">
          <Link to="/login">
            <Button>Go to Sign in</Button>
          </Link>
          <Link to="/">
            <Button variant="outline">Marketplace</Button>
          </Link>
        </div>
      </Card>
    </div>
  );
}
