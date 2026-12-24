import { Link } from 'react-router-dom';
import { LuBan } from 'react-icons/lu';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';

export function ForbiddenPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4">
      <Card className="w-full max-w-md p-8 text-center">
        <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-error/15 text-error">
          <LuBan className="h-6 w-6" aria-hidden="true" />
        </div>
        <h1 className="text-xl font-bold text-foreground">Access Denied</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          You do not have the required permissions or tenant membership to view this page.
        </p>
        <div className="mt-6 flex justify-center gap-3">
          <Link to="/">
            <Button>Return Home</Button>
          </Link>
        </div>
      </Card>
    </div>
  );
}
