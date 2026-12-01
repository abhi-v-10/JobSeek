import { existsSync } from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

function run(command, args, shell = false) {
  const result = spawnSync(command, args, { stdio: 'inherit', shell });
  if (result.error) throw result.error;
  if (result.status !== 0) process.exit(result.status ?? 1);
}

run(process.platform === 'win32' ? 'npm.cmd' : 'npm', ['--prefix', 'frontend', 'run', 'build'], process.platform === 'win32');
const isolatedPython = path.resolve('.vercel-build-venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
const python = existsSync(isolatedPython) ? isolatedPython : 'python';
run(python, ['backend/manage.py', 'collectstatic', '--noinput', '--settings=config.production']);
if (process.env.VERIFY_DEPLOYMENT_SERVICES === '1') {
  run(python, ['scripts/check_cloud_services.py']);
}
