import { type DispatchWorkflowParamsModel } from '@lib/backend/github/utils/dispatchWorkflow/dispatchWorkflow.models';
import { ExternalError } from '@lib/shared/core/errors/ExternalError/ExternalError';

export const dispatchWorkflow = async ({
  inputs,
  ref,
  repo,
  token,
  workflow,
}: DispatchWorkflowParamsModel): Promise<void> => {
  const response = await fetch(
    `https://api.github.com/repos/${repo}/actions/workflows/${workflow}/dispatches`,
    {
      body: JSON.stringify({ inputs, ref }),
      headers: {
        Accept: 'application/vnd.github+json',
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
        'X-GitHub-Api-Version': '2022-11-28',
      },
      method: 'POST',
    },
  );
  if (!response.ok) {
    throw new ExternalError(`GitHub workflow dispatch failed (${response.status})`);
  }
};
