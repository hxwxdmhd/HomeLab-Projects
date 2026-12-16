const fs = require('node:fs');
const path = require('node:path');
const platform = require('../packages/product-platform/index.cjs');
const root = path.join(__dirname, '..');
const catalog = JSON.parse(fs.readFileSync(path.join(root, 'catalog/projects.json'), 'utf8'));
const tasks = JSON.parse(fs.readFileSync(path.join(root, 'tasks/backlog.json'), 'utf8')).tasks;
platform.validateCatalog(catalog);
const ids = new Set(catalog.projects.map(p => p.id));
if (tasks.length !== ids.size || new Set(tasks.map(t => t.project_id)).size !== ids.size || tasks.some(t => !ids.has(t.project_id))) throw new Error('Task coverage mismatch');
const byProject = new Map(catalog.projects.map(p => [p.id, p]));
const byTask = new Map(tasks.map(t => [t.id, t]));
if (byTask.size !== tasks.length) throw new Error('Duplicate task ID');
for (const task of tasks) {
  const project = byProject.get(task.project_id);
  if (task.id !== 'TASK-' + project.id || task.product_id !== project.product_id || task.priority !== project.priority) {
    throw new Error('Task/project metadata mismatch: ' + task.id);
  }
  if (!Array.isArray(task.depends_on) || new Set(task.depends_on).size !== task.depends_on.length) throw new Error('Invalid dependencies: ' + task.id);
  for (const dep of task.depends_on) if (!byTask.has(dep)) throw new Error('Unknown dependency: ' + dep);
}
const visiting = new Set(), done = new Set();
function visit(id) {
  if (visiting.has(id)) throw new Error('Dependency cycle: ' + id);
  if (done.has(id)) return;
  visiting.add(id);
  for (const dep of byTask.get(id).depends_on) visit(dep);
  visiting.delete(id);
  done.add(id);
}
for (const id of byTask.keys()) visit(id);
for (const project of catalog.projects) {
  if (project.source_path && !fs.existsSync(path.join(root, project.source_path, 'pyproject.toml'))) throw new Error('Missing imported source: ' + project.id);
}
console.log(`Catalog valid: ${ids.size} entries, ${tasks.length} tasks, ${platform.listProducts().length} products`);
