#!/usr/bin/env node
/**
 * Forbid .js and .jsx files inside src/.
 * tsc --allowJs is false, so .jsx files would be silently ignored.
 */
import { readdirSync, statSync } from 'node:fs';
import { join, extname } from 'node:path';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const srcDir = join(__dirname, '..', 'src');

/**
 * @param {string} dir
 * @returns {string[]}
 */
function findJsFiles(dir) {
  /** @type {string[]} */
  const found = [];
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry);
    const stat = statSync(full);
    if (stat.isDirectory()) {
      found.push(...findJsFiles(full));
    } else {
      const ext = extname(entry);
      if (ext === '.js' || ext === '.jsx') {
        found.push(full);
      }
    }
  }
  return found;
}

const bad = findJsFiles(srcDir);
if (bad.length > 0) {
  console.error('ERROR: .js/.jsx files found in src/ — only .ts/.tsx is allowed:');
  for (const f of bad) {
    console.error(' ', f);
  }
  process.exit(1);
}
