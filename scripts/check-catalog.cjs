const fs = require('node:fs');
const path = require('node:path');
const platform = require('../packages/product-platform/index.cjs');
const root = path.join(__dirname, '..');
const catalog = JSON.parse(fs.readFileSync(path.join(root, 'catalog/projects.json'), 'utf8'));
const tasks = JSON.parse(fs.readFileSync(path.join(root, 'tasks/backlog.json'), 'utf8')).tasks;
platform.validateCatalog(catalog);
const ids = new Set(catalog.projects.map(p => p.id));
if (tasks.length !== ids.size || new Set(tasks.map(t => t.project_id)).size !== ids.size || tasks.some(t => !ids.has(t.project_id))) throw new Error('Task coverage mismatch');
for (const project of catalog.projects) {
  if (project.source_path && !fs.existsSync(path.join(root, project.source_path, 'pyproject.toml'))) throw new Error('Missing imported source: ' + project.id);
}
console.log(`Catalog valid: ${ids.size} entries, ${tasks.length} tasks, ${platform.listProducts().length} products`);
