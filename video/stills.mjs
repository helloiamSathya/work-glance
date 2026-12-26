// Draws moments of the film onto one sheet. Run: node stills.mjs Wide|Vertical sheet.png seconds...
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
const [id, sheet, ...times] = process.argv.slice(2);
const browserExecutable = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const serveUrl = await bundle({entryPoint: path.resolve('src/index.tsx')});
const composition = await selectComposition({serveUrl, id, browserExecutable});
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'wg-'));
await Promise.all([0, 1, 2, 3].map(async (lane) => {
  for (let i = lane; i < times.length; i += 4)
    await renderStill({composition, serveUrl, browserExecutable, logLevel: 'error', frame: Math.min(composition.durationInFrames - 1, Math.round(times[i] * composition.fps)), output: path.join(dir, `${String(i).padStart(3, '0')}.png`)});
}));
const wide = composition.width > composition.height, cols = wide ? 3 : 6, w = wide ? 640 : 320;
execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', path.join(dir, '%03d.png'), '-vf', `scale=${w}:-1,tile=${cols}x${Math.ceil(times.length / cols)}:padding=6:color=white`, '-frames:v', '1', '-update', '1', sheet]);
fs.rmSync(dir, {recursive: true});
console.log(sheet, times.length, 'frames');
