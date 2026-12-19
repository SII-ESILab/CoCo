import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';

import { translate } from '../citynav/sim/i18n.mjs';

test('Both languages keep task identifiers and units stable', () => {
  const text = '场景 · native-04-s08 · 剩余时间 12 s';
  assert.equal(translate(text, 'en'), 'Scene · native-04-s08 · Time left 12 s');
  assert.equal(translate(text, 'zh'), text);
  assert.equal(translate('CoCo / POIBench / 3DGS', 'en'), 'CoCo / POIBench / 3DGS');
  assert.equal(translate(0, 'en'), 0);
});

test('Each interface has one language switch and both dashboards use shared assets', async () => {
  for (const path of ['citynav/sim', 'citynav/studio/static', 'abotn_bench/web/static']) {
    const html = await readFile(new URL('../' + path + '/index.html', import.meta.url), 'utf8');
    assert.equal(html.match(/<button [^>]*data-language/g)?.length, 1);
    if (path.endsWith('/static')) {
      assert.match(html, /src="\/i18n.mjs"/);
      assert.match(html, /src="\/studio-assets\/studio.js"/);
    }
  }
});
