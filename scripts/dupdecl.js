// usage: NODE_PATH=/opt/node-tools/node_modules node scripts/dupdecl.js app/OLD.html app/NEW.html
// names declared more than once in the same scope (a second function declaration silently replaces the first): the
// new file must not have any that the old one did not have
const fs = require('fs'), espree = require('espree'), scope = require('eslint-scope');
const dups = (file) => {
  const t = fs.readFileSync(file, 'utf8'), m = [...t.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x => x[1]).sort((a, b) => b.length - a.length)[0];
  const ast = espree.parse(m, { ecmaVersion: 'latest', sourceType: 'script', range: true });
  const sm = scope.analyze(ast, { ecmaVersion: 2022, sourceType: 'script' }), out = new Set();
  for (const s of sm.scopes) for (const v of s.variables) if (v.defs.length > 1 && v.defs.some(d => d.type === 'FunctionName')) out.add(`${v.name} (${v.defs.map(d => d.type).join(', ')})`);
  return out;
};
const a = dups(process.argv[2]), b = dups(process.argv[3]), more = [...b].filter(x => !a.has(x));
console.log('declared twice only in the new file:', more);
process.exit(more.length ? 1 : 0);
