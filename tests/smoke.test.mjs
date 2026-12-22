import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';

const read = path => readFileSync(new URL('../' + path, import.meta.url));
const html = read('index.html').toString();

function checkSyntax(source, type) {
  const result = spawnSync(process.execPath, ['--check', '--input-type=' + type], {
    input: source, encoding: 'utf8'
  });
  assert.equal(result.status, 0, result.stderr);
}

test('Game modules parse without running game or network code', () => {
  const modules = [...html.matchAll(/<script type="module">([\s\S]*?)<\/script>/g)];
  assert.ok(modules.length);
  for (const [, source] of modules) checkSyntax(source, 'module');
});

test('Service worker parses', () => checkSyntax(read('sw.js'), 'commonjs'));

test('Title, metadata and multiplayer protocol agree', () => {
  const version = html.match(/name="app-version" content="(\d+\.\d+\.\d+(?:-dev|-rc)?)"/)?.[1];
  assert.ok(version);
  assert.equal(html.match(/<title>.* v([^<]+)<\/title>/)?.[1], version);
  assert.equal(html.match(/const NET_VERSION\s*=\s*'([^']+)'/)?.[1], version);
});

test('Manifest launches the game and icons match declared dimensions', () => {
  const manifest = JSON.parse(read('manifest.webmanifest'));
  assert.equal(manifest.start_url, './index.html');
  assert.ok(manifest.icons.length);
  for (const {src, sizes} of [...manifest.icons, {src:'icon-180.png', sizes:'180x180'}]) {
    const png = read(src);
    assert.equal(png.subarray(0,8).toString('hex'), '89504e470d0a1a0a');
    assert.equal(png.readUInt32BE(16) + 'x' + png.readUInt32BE(20), sizes);
  }
});

test('Engine import and service worker cache match the app build',()=>{
 const version=html.match(/name="app-version" content="([^"]+)"/)[1];
 const sw=read('sw.js').toString();
 const path='./engine.mjs?v='+version;
 assert.ok(html.includes("from '"+path+"'"));
 assert.ok(sw.includes("'"+path+"'"));
 assert.ok(sw.includes("'kickbase-shell-"+version+"-icon7'"));
 assert.ok(html.includes('VERSION '+version));
});

test('KICKBASE installation metadata uses the new opaque PNGs and offline URLs',()=>{
  const manifest=JSON.parse(read('manifest.webmanifest'));
  const sw=read('sw.js').toString();
  assert.equal(manifest.name,'KICKBASE');
  assert.equal(manifest.short_name,'KICKBASE');
  assert.ok(html.includes('name="apple-mobile-web-app-title" content="KICKBASE"'));
  assert.ok(html.includes('rel="apple-touch-icon" sizes="180x180" href="./icon-180.png?v=7"'));
  assert.ok(html.includes('rel="icon" type="image/png" sizes="192x192" href="./icon-192.png?v=7"'));
  assert.ok(html.includes('href="./manifest.webmanifest?v=7"'));
  assert.ok(sw.includes("'./manifest.webmanifest?v=7'"));
  for(const size of [180,192,512,1024]){
    const path='./icon-'+size+'.png';
    const png=read(path);
    assert.equal(png.readUInt32BE(16),size);
    assert.equal(png.readUInt32BE(20),size);
    assert.equal(png[25],2,'opaque truecolor');
    if(size!==1024)assert.ok(sw.includes("'"+path+"?v=7'"));
    if(size===192||size===512)assert.ok(manifest.icons.some(i=>i.src===path+'?v=7'&&i.type==='image/png'&&i.purpose==='any maskable'));
  }
});
