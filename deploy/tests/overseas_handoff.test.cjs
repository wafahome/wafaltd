// Node-only tests for overseas links (no browser, network or credentials).
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const code = fs.readFileSync(path.resolve(__dirname, '../static/overseas-handoff.js'), 'utf8');

function execute(search, quoteSku, lang = 'en') {
  const anchors = [
    { href: 'https://www.wafa.ltd/' + lang + '/wholesale/quote/' },
    { dataset: { quoteSku }, href: '#quote' },
  ];
  const scope = {
    location: { search }, URL, URLSearchParams,
    document: {
      documentElement: { lang },
      querySelectorAll(selector) {
        return selector === '[data-quote-handoff]' ? [anchors[0]] : [anchors[1]];
      },
    },
  };
  vm.runInNewContext(code, scope);
  return anchors;
}

const good = execute('?sku=S001A04N&email=private%40example.com&qty=100&token=secret', 'S001A07S');
assert.equal(good[0].href, 'https://www.wafa.ltd/en/wholesale/quote/?sku=S001A04N');
assert.equal(good[1].href, 'https://www.wafa.ltd/en/wholesale/quote/?sku=S001A07S');
const traditional = execute('', 'S001A07S', 'zh-Hant-TW');
assert.equal(traditional[1].href, 'https://www.wafa.ltd/zh-tw/wholesale/quote/?sku=S001A07S');
const invalid = execute('?sku=https%3A%2F%2Fevil.example&email=private%40example.com', 'javascript:alert(1)');
assert.equal(invalid[0].href, 'https://www.wafa.ltd/en/wholesale/quote/');
assert.equal(invalid[1].href, 'https://www.wafa.ltd/en/wholesale/quote/');
assert.ok(!JSON.stringify(good).includes('private%40example.com'));
assert.ok(!JSON.stringify(good).includes('qty='));
assert.ok(!JSON.stringify(good).includes('token='));
console.log('Overseas SKU-only handoff tests passed');
