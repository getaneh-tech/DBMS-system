import fs from 'fs';
import path from 'path';
import react from '@vitejs/plugin-react';
import type { Plugin } from 'vite';
import { defineConfig } from 'vitest/config';

type AppTarget = 'admin' | 'business' | 'marketplace';

const TARGET_PORTS: Record<AppTarget, number> = {
  admin: 8080,
  business: 8070,
  marketplace: 8060,
};

function resolveTarget(): AppTarget {
  const raw = (process.env.VITE_APP_TARGET ?? 'marketplace').toLowerCase();
  if (raw === 'admin' || raw === 'business' || raw === 'marketplace') {
    return raw;
  }
  return 'marketplace';
}

function appEntryPlugin(target: AppTarget, htmlFile: string): Plugin {
  return {
    name: 'dbms-app-entry',
    configureServer(server) {
      server.middlewares.use((req, _res, next) => {
        const url = req.url?.split('?')[0] ?? '/';
        const isAsset =
          url.startsWith('/@') ||
          url.startsWith('/src/') ||
          url.startsWith('/node_modules/') ||
          url.startsWith('/api/') ||
          path.extname(url) !== '';
        if (!isAsset) {
          req.url = `/${htmlFile}`;
        }
        next();
      });
    },
    configurePreviewServer(server) {
      server.middlewares.use((req, _res, next) => {
        const url = req.url?.split('?')[0] ?? '/';
        if (!path.extname(url)) {
          req.url = '/index.html';
        }
        next();
      });
    },
    closeBundle() {
      const outDir = path.resolve(__dirname, 'dist', target);
      const builtHtml = path.join(outDir, htmlFile);
      const indexHtml = path.join(outDir, 'index.html');
      if (fs.existsSync(builtHtml)) {
        fs.renameSync(builtHtml, indexHtml);
      }
    },
  };
}

const target = resolveTarget();
const htmlFile = `${target}.html`;
const defaultPort = TARGET_PORTS[target];

export default defineConfig({
  plugins: [react(), appEntryPlugin(target, htmlFile)],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    host: '0.0.0.0',
    port: defaultPort,
    strictPort: true,
    proxy: {
      '/api': {
        target: process.env.VITE_DEV_PROXY_TARGET ?? 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  preview: {
    host: '0.0.0.0',
    port: defaultPort,
    strictPort: true,
  },
  build: {
    outDir: `dist/${target}`,
    emptyOutDir: true,
    rollupOptions: {
      input: path.resolve(__dirname, htmlFile),
    },
  },
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    css: true,
  },
});
