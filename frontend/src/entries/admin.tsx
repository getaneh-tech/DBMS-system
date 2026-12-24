import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { AppProviders } from '@/app/AppProviders';
import { AdminRouter } from '@/routes/AdminRouter';
import '@/index.css';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <AppProviders>
      <AdminRouter />
    </AppProviders>
  </StrictMode>,
);
