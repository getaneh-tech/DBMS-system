import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { AppProviders } from '@/app/AppProviders';
import { MarketplaceRouter } from '@/routes/MarketplaceRouter';
import '@/index.css';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <AppProviders>
      <MarketplaceRouter />
    </AppProviders>
  </StrictMode>,
);
