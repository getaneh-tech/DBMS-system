import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { LuUserCheck } from 'react-icons/lu';
import { useGetCurrentSessionQuery } from '@/api/authApi';
import { useAcceptInvitationMutation } from '@/api/employeeApi';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { useAppDispatch } from '@/hooks/storeHooks';
import { useAuth } from '@/hooks/useAuth';
import { setActiveTenantId, setSession } from '@/store/authSlice';
import { extractApiErrorMessage } from '@/utils/errors';

export function AcceptInvitationPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token')?.trim() ?? '';
  const { isAuthenticated, user } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const [accepted, setAccepted] = useState(false);
  const [acceptInvitation, { isLoading }] = useAcceptInvitationMutation();
  const { refetch: refetchSession } = useGetCurrentSessionQuery();
  const dispatch = useAppDispatch();
  const navigate = useNavigate();

  const handleAccept = async () => {
    setError(null);
    try {
      const resp = await acceptInvitation({ token }).unwrap();
      setAccepted(true);
      const sessionRes = await refetchSession();
      if (sessionRes.data?.data) {
        dispatch(setSession(sessionRes.data.data));
        dispatch(setActiveTenantId(resp.data.tenant));
      }
      setTimeout(() => navigate('/', { replace: true }), 800);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not accept this invitation.'));
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4 py-12">
      <Card className="w-full max-w-md p-6 text-center sm:p-8">
        <span className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-accent text-primary">
          <LuUserCheck className="h-6 w-6" aria-hidden="true" />
        </span>
        <h1 className="text-2xl font-bold text-foreground">Business Invitation</h1>

        {!token ? (
          <Alert variant="error" className="mt-4">
            Invitation token is missing. Please open the full link sent to your email.
          </Alert>
        ) : !isAuthenticated ? (
          <div className="mt-4 space-y-4">
            <p className="text-sm text-muted-foreground">
              Please sign in (or create an account) with the invited email address to accept.
            </p>
            <div className="flex justify-center gap-3">
              <Link to={`/login`}>
                <Button>Sign in</Button>
              </Link>
              <Link to="/register">
                <Button variant="outline">Create account</Button>
              </Link>
            </div>
          </div>
        ) : accepted ? (
          <Alert variant="success" className="mt-4">
            Invitation accepted! Redirecting to your business workspace...
          </Alert>
        ) : (
          <div className="mt-4 space-y-4">
            <p className="text-sm text-muted-foreground">
              Signed in as <span className="font-medium text-foreground">{user?.email}</span>. Click
              below to join the business workspace.
            </p>
            {error && <Alert variant="error">{error}</Alert>}
            <Button className="w-full" isLoading={isLoading} onClick={handleAccept}>
              Accept Invitation
            </Button>
          </div>
        )}
      </Card>
    </div>
  );
}
