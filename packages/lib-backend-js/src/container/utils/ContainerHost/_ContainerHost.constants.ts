export const _GCLOUD_DEPLOY_OPTIONS = [
  // requests are verified by the worker: the orchestrator cannot sign in to Google
  '--allow-unauthenticated',
  '--cpu-boost',
  '--format=value(status.url)',
  '--max-instances=3',
  '--min-instances=0',
  '--timeout=3600',
];
