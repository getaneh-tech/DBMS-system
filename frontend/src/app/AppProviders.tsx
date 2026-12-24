import { useEffect, type ReactNode } from 'react';
import { Provider } from 'react-redux';
import { useFetchCsrfQuery, useGetCurrentSessionQuery } from '@/api/authApi';
import { useAppDispatch, useAppSelector } from '@/hooks/storeHooks';
import { store } from '@/store';
import { clearSession, setSession } from '@/store/authSlice';

function SessionBootstrap({ children }: { children: ReactNode }) {
  const dispatch = useAppDispatch();
  const themeMode = useAppSelector((state) => state.theme.mode);

  useFetchCsrfQuery();
  const { data, isSuccess, isError } = useGetCurrentSessionQuery();

  useEffect(() => {
    const root = document.documentElement;
    if (themeMode === 'dark') {
      root.classList.add('dark');
    } else {
      root.classList.remove('dark');
    }
  }, [themeMode]);

  useEffect(() => {
    if (isSuccess && data?.data) {
      dispatch(setSession(data.data));
    } else if (isError) {
      dispatch(clearSession());
    }
  }, [isSuccess, isError, data, dispatch]);

  return <>{children}</>;
}

export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <Provider store={store}>
      <SessionBootstrap>{children}</SessionBootstrap>
    </Provider>
  );
}
