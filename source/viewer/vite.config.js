import { defineConfig } from 'vite';
import { viteSingleFile } from 'vite-plugin-singlefile';
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

// Build id = hash of everything that goes into the page (same source -> same id). It is baked into the page and
// written to dist/version.json; publish_site.sh puts both on the site, and an open page reloads itself when the
// published version.json names a different build.
const here = dirname(fileURLToPath(import.meta.url));
const h = createHash('sha256');
(function walk(d) {
  for (const f of readdirSync(d).sort()) {
    const p = join(d, f);
    if (statSync(p).isDirectory()) walk(p); else { h.update(p.slice(here.length)); h.update(readFileSync(p)); }
  }
})(join(here, 'src'));
h.update(readFileSync(join(here, 'index.html')));
const BUILD_ID = h.digest('hex').slice(0, 12);

export default defineConfig({
  plugins: [viteSingleFile(), {
    name: 'version-file',
    closeBundle() { writeFileSync(join(here, 'dist', 'version.json'), JSON.stringify({ build: BUILD_ID }) + '\n'); },
  }],
  define: { __BUILD_ID__: JSON.stringify(BUILD_ID) },
  assetsInclude: ['**/*.glb'],
  build: { assetsInlineLimit: 1e9, chunkSizeWarningLimit: 1e9, reportCompressedSize: false },
});
