export const _SSH_OPTIONS = [
  '-o',
  'BatchMode=yes',
  '-o',
  'ConnectTimeout=30',
  '-o',
  'ServerAliveInterval=30',
  '-o',
  'StrictHostKeyChecking=yes',
];

export const _DOCKER_RUN_OPTIONS = [
  '--detach',
  '--init',
  '--log-driver=json-file',
  '--log-opt=max-file=3',
  '--log-opt=max-size=10m',
  '--restart=unless-stopped',
  '--stop-timeout=300',
];
