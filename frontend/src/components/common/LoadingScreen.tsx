interface LoadingScreenProps {
  label?: string;
}

export function LoadingScreen({ label = 'Loading your workspace...' }: LoadingScreenProps) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="flex min-h-screen flex-col items-center justify-center gap-3 bg-background text-foreground"
    >
      <div
        className="h-9 w-9 animate-spin rounded-full border-4 border-primary/25 border-t-primary"
        aria-hidden="true"
      />
      <p className="text-sm font-medium text-muted-foreground">{label}</p>
    </div>
  );
}
