import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { AppProviders } from '@/app/AppProviders';
import { BusinessRouter } from '@/routes/BusinessRouter';
import '@/index.css';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <AppProviders>
      <BusinessRouter />
    </AppProviders>
  </StrictMode>,
);
