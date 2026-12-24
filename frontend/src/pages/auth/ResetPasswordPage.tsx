import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Link, useSearchParams } from 'react-router-dom';
import { LuKeyRound } from 'react-icons/lu';
import { useConfirmPasswordResetMutation } from '@/api/authApi';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import {
  passwordResetConfirmSchema,
  type PasswordResetConfirmValues,
} from '@/schemas/auth';
import { extractApiErrorMessage } from '@/utils/errors';

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token')?.trim() ?? '';
  const [serverError, setServerError] = useState<string | null>(null);
  const [completed, setCompleted] = useState(false);
  const [confirmReset, { isLoading }] = useConfirmPasswordResetMutation();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<PasswordResetConfirmValues>({
    resolver: zodResolver(passwordResetConfirmSchema),
    defaultValues: { new_password: '', new_password_confirm: '' },
  });

  const onSubmit = async (values: PasswordResetConfirmValues) => {
    setServerError(null);
    try {
      await confirmReset({
        token,
        new_password: values.new_password,
        new_password_confirm: values.new_password_confirm,
      }).unwrap();
      setCompleted(true);
    } catch (error) {
      setServerError(extractApiErrorMessage(error, 'Password reset link is invalid or expired.'));
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4 py-12">
      <Card className="w-full max-w-md p-6 sm:p-8">
        <div className="mb-6 flex flex-col items-center text-center">
          <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-accent text-primary">
            <LuKeyRound className="h-6 w-6" aria-hidden="true" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Set a new password</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Choose a strong password for your DBMS account.
          </p>
        </div>

        {!token ? (
          <Alert variant="error" className="mb-4">
            Password reset token is missing. Please use the link sent to your email.
          </Alert>
        ) : completed ? (
          <div className="space-y-4">
            <Alert variant="success">
              Your password has been updated. All previous sessions have been revoked.
            </Alert>
            <Link to="/login" className="block">
              <Button className="w-full">Continue to Sign in</Button>
            </Link>
          </div>
        ) : (
          <>
            {serverError && (
              <Alert variant="error" className="mb-4">
                {serverError}
              </Alert>
            )}
            <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
              <Input
                label="New password"
                type="password"
                autoComplete="new-password"
                placeholder="At least 10 characters"
                error={errors.new_password?.message}
                {...register('new_password')}
              />
              <Input
                label="Confirm new password"
                type="password"
                autoComplete="new-password"
                placeholder="Re-enter new password"
                error={errors.new_password_confirm?.message}
                {...register('new_password_confirm')}
              />
              <Button type="submit" className="w-full" isLoading={isLoading}>
                Update password
              </Button>
            </form>
          </>
        )}

        <p className="mt-6 text-center text-sm text-muted-foreground">
          <Link to="/login" className="font-medium text-primary hover:underline">
            Back to sign in
          </Link>
        </p>
      </Card>
    </div>
  );
}
