// usage: NODE_PATH=/opt/node-tools/node_modules node scripts/through.js app/OLD.html app/NEW.html
// names the bundle uses without declaring them (globals): a removed declaration still in use would show up here
const fs = require('fs'), espree = require('espree'), scope = require('eslint-scope');
const names = (file) => {
  const t = fs.readFileSync(file, 'utf8'), m = [...t.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x => x[1]).sort((a, b) => b.length - a.length)[0];
  const ast = espree.parse(m, { ecmaVersion: 'latest', sourceType: 'script', range: true });
  const sm = scope.analyze(ast, { ecmaVersion: 2022, sourceType: 'script' });
  return new Set(sm.globalScope.through.map(r => r.identifier.name));
};
const a = names(process.argv[2]), b = names(process.argv[3]);
console.log('undeclared names only in the new file:', [...b].filter(x => !a.has(x)));
console.log('undeclared names only in the old file:', [...a].filter(x => !b.has(x)));
