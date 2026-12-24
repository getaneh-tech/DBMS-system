import { Link } from 'react-router-dom';
import { LuShieldAlert } from 'react-icons/lu';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';

export function UnauthorizedPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4">
      <Card className="w-full max-w-md p-8 text-center">
        <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-warning/15 text-warning">
          <LuShieldAlert className="h-6 w-6" aria-hidden="true" />
        </div>
        <h1 className="text-xl font-bold text-foreground">Authentication Required</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Please sign in with an active account to access this area.
        </p>
        <div className="mt-6 flex justify-center gap-3">
          <Link to="/login">
            <Button>Go to Sign in</Button>
          </Link>
          <Link to="/">
            <Button variant="outline">Back to Marketplace</Button>
          </Link>
        </div>
      </Card>
    </div>
  );
}
