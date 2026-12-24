import { AppProviders } from '@/app/AppProviders';
import { MarketplaceRouter } from '@/routes/MarketplaceRouter';

export function App() {
  return (
    <AppProviders>
      <MarketplaceRouter />
    </AppProviders>
  );
}

export default App;
