import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Link, useNavigate } from 'react-router-dom';
import { LuUserPlus } from 'react-icons/lu';
import { useRegisterMutation } from '@/api/authApi';
import { GoogleSignInButton } from '@/components/auth/GoogleSignInButton';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { useAppDispatch } from '@/hooks/storeHooks';
import { registerSchema, type RegisterFormValues } from '@/schemas/auth';
import { setSession } from '@/store/authSlice';
import { extractApiErrorMessage } from '@/utils/errors';

export function RegisterPage() {
  const [serverError, setServerError] = useState<string | null>(null);
  const [registerAccount, { isLoading }] = useRegisterMutation();
  const dispatch = useAppDispatch();
  const navigate = useNavigate();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      first_name: '',
      last_name: '',
      email: '',
      phone_number: '',
      password: '',
      password_confirm: '',
    },
  });

  const onSubmit = async (values: RegisterFormValues) => {
    setServerError(null);
    try {
      const response = await registerAccount(values).unwrap();
      dispatch(setSession(response.data));
      navigate('/', { replace: true });
    } catch (error) {
      setServerError(extractApiErrorMessage(error, 'Could not create your account.'));
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4 py-12">
      <Card className="w-full max-w-lg p-6 sm:p-8">
        <div className="mb-6 flex flex-col items-center text-center">
          <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-accent text-primary">
            <LuUserPlus className="h-6 w-6" aria-hidden="true" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Create your account</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Join the Digital Business Management System platform.
          </p>
        </div>

        {serverError && (
          <Alert variant="error" className="mb-4">
            {serverError}
          </Alert>
        )}

        <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Input
              label="First name"
              autoComplete="given-name"
              placeholder="Abebe"
              error={errors.first_name?.message}
              {...register('first_name')}
            />
            <Input
              label="Last name"
              autoComplete="family-name"
              placeholder="Bekele"
              error={errors.last_name?.message}
              {...register('last_name')}
            />
          </div>

          <Input
            label="Email address"
            type="email"
            autoComplete="email"
            placeholder="name@example.com"
            error={errors.email?.message}
            {...register('email')}
          />

          <Input
            label="Phone number (optional)"
            type="tel"
            autoComplete="tel"
            placeholder="+251911000000"
            error={errors.phone_number?.message}
            {...register('phone_number')}
          />

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Input
              label="Password"
              type="password"
              autoComplete="new-password"
              placeholder="At least 10 characters"
              error={errors.password?.message}
              {...register('password')}
            />
            <Input
              label="Confirm password"
              type="password"
              autoComplete="new-password"
              placeholder="Re-enter password"
              error={errors.password_confirm?.message}
              {...register('password_confirm')}
            />
          </div>

          <Button type="submit" className="w-full" isLoading={isLoading}>
            Create account
          </Button>
        </form>

        <div className="my-5 flex items-center gap-3">
          <span className="h-px flex-1 bg-border" />
          <span className="text-xs uppercase tracking-wide text-muted-foreground">or</span>
          <span className="h-px flex-1 bg-border" />
        </div>

        <GoogleSignInButton
          text="signup_with"
          onSuccess={() => navigate('/', { replace: true })}
          onError={(msg) => setServerError(msg)}
        />

        <p className="mt-6 text-center text-sm text-muted-foreground">
          Already have an account?{' '}
          <Link to="/login" className="font-medium text-primary hover:underline">
            Sign in
          </Link>
        </p>
      </Card>
    </div>
  );
}
