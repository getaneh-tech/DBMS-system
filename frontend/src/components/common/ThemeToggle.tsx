import { LuMoon, LuSun } from 'react-icons/lu';
import { useAppDispatch, useAppSelector } from '@/hooks/storeHooks';
import { toggleTheme } from '@/store/themeSlice';

export function ThemeToggle() {
  const mode = useAppSelector((state) => state.theme.mode);
  const dispatch = useAppDispatch();

  return (
    <button
      type="button"
      onClick={() => dispatch(toggleTheme())}
      aria-label={`Switch to ${mode === 'light' ? 'dark' : 'light'} mode`}
      className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-border bg-card text-foreground transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
    >
      {mode === 'light' ? (
        <LuMoon className="h-4 w-4" aria-hidden="true" />
      ) : (
        <LuSun className="h-4 w-4" aria-hidden="true" />
      )}
    </button>
  );
}
