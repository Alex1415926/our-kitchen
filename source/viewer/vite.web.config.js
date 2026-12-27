import { defineConfig } from 'vite';
// multi-file build (page + separate assets) for hosting
export default defineConfig({
  base: './',
  assetsInclude: ['**/*.glb'],
  build: { outDir: 'dist-web', assetsInlineLimit: 0, chunkSizeWarningLimit: 1e9, reportCompressedSize: false },
});
