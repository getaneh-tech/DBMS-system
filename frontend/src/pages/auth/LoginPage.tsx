import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LuLock } from 'react-icons/lu';
import { useLoginMutation } from '@/api/authApi';
import { GoogleSignInButton } from '@/components/auth/GoogleSignInButton';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { useAppDispatch } from '@/hooks/storeHooks';
import { loginSchema, type LoginFormValues } from '@/schemas/auth';
import { setSession } from '@/store/authSlice';
import { extractApiErrorMessage } from '@/utils/errors';
import { getSafeRedirectPath } from '@/utils/navigation';

interface LocationState {
  from?: { pathname?: string };
}

export function LoginPage() {
  const [serverError, setServerError] = useState<string | null>(null);
  const [login, { isLoading }] = useLoginMutation();
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const location = useLocation();
  const state = location.state as LocationState | null;

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', password: '' },
  });

  const redirectAfterAuth = () => {
    const safePath = getSafeRedirectPath(state?.from?.pathname);
    navigate(safePath ?? '/', { replace: true });
  };

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    try {
      const response = await login(values).unwrap();
      dispatch(setSession(response.data));
      redirectAfterAuth();
    } catch (error) {
      setServerError(extractApiErrorMessage(error, 'Invalid email or password.'));
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4 py-12">
      <Card className="w-full max-w-md p-6 sm:p-8">
        <div className="mb-6 flex flex-col items-center text-center">
          <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-accent text-primary">
            <LuLock className="h-6 w-6" aria-hidden="true" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Sign in to DBMS</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Access your marketplace, business workspace, or admin console.
          </p>
        </div>

        {serverError && (
          <Alert variant="error" className="mb-4">
            {serverError}
          </Alert>
        )}

        <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
          <Input
            label="Email address"
            type="email"
            autoComplete="email"
            placeholder="name@example.com"
            error={errors.email?.message}
            {...register('email')}
          />

          <div className="space-y-1.5">
            <Input
              label="Password"
              type="password"
              autoComplete="current-password"
              placeholder="Enter your password"
              error={errors.password?.message}
              {...register('password')}
            />
            <div className="flex justify-end">
              <Link to="/forgot-password" className="text-xs font-medium text-primary hover:underline">
                Forgot password?
              </Link>
            </div>
          </div>

          <Button type="submit" className="w-full" isLoading={isLoading}>
            Sign in
          </Button>
        </form>

        <div className="my-5 flex items-center gap-3">
          <span className="h-px flex-1 bg-border" />
          <span className="text-xs uppercase tracking-wide text-muted-foreground">or</span>
          <span className="h-px flex-1 bg-border" />
        </div>

        <GoogleSignInButton
          text="continue_with"
          onSuccess={() => redirectAfterAuth()}
          onError={(msg) => setServerError(msg)}
        />

        <p className="mt-6 text-center text-sm text-muted-foreground">
          New to DBMS?{' '}
          <Link to="/register" className="font-medium text-primary hover:underline">
            Create an account
          </Link>
        </p>
      </Card>
    </div>
  );
}
