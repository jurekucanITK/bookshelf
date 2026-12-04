import { spawnSync } from 'node:child_process'
import { existsSync, readFileSync } from 'node:fs'
import path from 'node:path'

const input = JSON.parse(readFileSync(0, 'utf8') || '{}')
const filePath = input.tool_input?.file_path
if (!filePath) process.exit(0)

const root = process.env.CLAUDE_PROJECT_DIR || process.cwd()
const file = path.resolve(root, filePath)
const rel = path.relative(root, file).split(path.sep).join('/')

function run(command, args, cwd) {
  const result = spawnSync(command, args, { cwd, encoding: 'utf8', shell: process.platform === 'win32' })
  if (result.status !== 0) {
    process.stderr.write(`Lint napake v ${rel}:\n${result.stdout}${result.stderr}`)
    process.exit(2)
  }
}

if (rel.startsWith('backend/') && rel.endsWith('.py')) {
  const backend = path.join(root, 'backend')
  const ruff = [
    path.join(backend, '.venv', 'Scripts', 'ruff.exe'),
    path.join(backend, '.venv', 'bin', 'ruff'),
  ].find(existsSync)
  if (!ruff) process.exit(0)
  run(ruff, ['check', '--fix', '--force-exclude', '--quiet', path.relative(backend, file)], backend)
}

if (rel.startsWith('frontend/') && /\.(js|jsx)$/.test(rel)) {
  const frontend = path.join(root, 'frontend')
  if (!existsSync(path.join(frontend, 'node_modules', 'oxlint'))) process.exit(0)
  run('npx', ['oxlint', '--fix', '--deny-warnings', path.relative(frontend, file)], frontend)
}