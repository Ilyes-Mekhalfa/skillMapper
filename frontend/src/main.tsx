/**
 * Application entry point.
 * Mounts the Providers component (which includes React.StrictMode) on #root.
 */
import { createRoot } from 'react-dom/client';

import { Providers } from '@/app/providers';

const rootElement = document.getElementById('root');
if (!rootElement) {
  throw new Error('[SkillMapper] #root element not found in the DOM.');
}

createRoot(rootElement).render(<Providers />);
