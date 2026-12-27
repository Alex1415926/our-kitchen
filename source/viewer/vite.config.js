import { defineConfig } from 'vite';
import { viteSingleFile } from 'vite-plugin-singlefile';
export default defineConfig({
  plugins: [viteSingleFile()],
  assetsInclude: ['**/*.glb'],
  build: { assetsInlineLimit: 1e9, chunkSizeWarningLimit: 1e9, reportCompressedSize: false },
});
