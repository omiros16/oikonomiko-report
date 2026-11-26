// usage: NODE_PATH=/opt/node-tools/node_modules node scripts/unused.js app/X.html <function name>
// variables of one function of the bundle that are never read (only declared or written)
const fs = require('fs'), espree = require('espree'), scope = require('eslint-scope');
const [, , file, fname] = process.argv;
const t = fs.readFileSync(file, 'utf8'), m = [...t.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x => x[1]).sort((a, b) => b.length - a.length)[0];
const ast = espree.parse(m, { ecmaVersion: 'latest', sourceType: 'script', range: true });
const sm = scope.analyze(ast, { ecmaVersion: 2022, sourceType: 'script' });
const fn = sm.scopes.find(s => s.type === 'function' && s.block.id && s.block.id.name === fname);
if (!fn) throw new Error('no function ' + fname);
const walk = (s, out) => { out.push(s); s.childScopes.forEach(c => walk(c, out)); return out; };
for (const s of walk(fn, [])) for (const v of s.variables) {
  if (v.name === 'arguments') continue;
  const reads = v.references.filter(r => r.isRead()).length, writes = v.references.filter(r => r.isWrite()).length;
  if (!reads) {
    const d = v.defs[0], r = d && d.node.range;
    console.log(`${s === fn ? 'top ' : 'inner'} ${v.name.padEnd(6)} writes=${writes} def=${d ? d.type : '?'} :: ${r ? m.slice(r[0], Math.min(r[1], r[0] + 140)).replace(/\s+/g, ' ') : ''}`);
  }
}
