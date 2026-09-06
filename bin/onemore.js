#!/usr/bin/env node
'use strict';

// npm entry point: find a suitable Python and hand every argument to
// scripts/search.py untouched. No shell in between (arguments are never
// re-parsed or evaluated) and no cwd override — search.py fixes sys.path
// itself, and relative paths must resolve against the directory the user
// ran `onemore` from, not the package directory.

const { spawnSync } = require('child_process');
const path = require('path');
const fs = require('fs');

const MIN_PYTHON = [3, 9];
const searchPy = path.join(__dirname, '..', 'scripts', 'search.py');

if (!fs.existsSync(searchPy)) {
  console.error('Error: search.py not found at', searchPy);
  process.exit(1);
}

// Interpreter candidates in preference order. `py -3` is the Windows launcher.
const CANDIDATES = process.platform === 'win32'
  ? [['py', ['-3']], ['python', []], ['python3', []]]
  : [['python3', []], ['python', []]];

function probe(cmd, baseArgs) {
  const r = spawnSync(cmd, [...baseArgs, '--version'], { encoding: 'utf8' });
  if (r.error || r.status !== 0) return null;
  // Python 2 prints its version to stderr, Python 3 to stdout.
  const m = /Python (\d+)\.(\d+)(?:\.\d+)?/.exec(`${r.stdout || ''}${r.stderr || ''}`);
  if (!m) return null;
  return { cmd, baseArgs, major: +m[1], minor: +m[2], label: m[0].slice('Python '.length) };
}

const found = [];
let python = null;
for (const [cmd, baseArgs] of CANDIDATES) {
  const p = probe(cmd, baseArgs);
  if (!p) continue;
  found.push(`${cmd} = ${p.label}`);
  if (p.major > MIN_PYTHON[0] || (p.major === MIN_PYTHON[0] && p.minor >= MIN_PYTHON[1])) {
    python = p;
    break;
  }
}

if (!python) {
  console.error(
    `OneMore needs Python ${MIN_PYTHON.join('.')}+ on your PATH ` +
    `(found: ${found.length ? found.join(', ') : 'none'}).`
  );
  console.error('Install it from https://www.python.org/downloads/ (macOS: `brew install python`).');
  process.exit(1);
}

const result = spawnSync(
  python.cmd,
  [...python.baseArgs, searchPy, ...process.argv.slice(2)],
  { stdio: 'inherit' }
);

if (result.error) {
  console.error(`Failed to run ${python.cmd}: ${result.error.message}`);
  process.exit(1);
}
process.exit(result.status === null ? 1 : result.status);
