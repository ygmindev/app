import { type HostedContainerModel } from '@lib/backend/container/utils/ContainerHost/ContainerHost.models';
import { type RegisteredWorkerModel } from '@lib/backend/orchestrator/utils/WorkerRegistry/WorkerRegistry.models';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { staleWorkers } from '@tool/task/orchestrator/utils/staleWorkers/staleWorkers';

const { displayName } = withTest({ staleWorkers });

const container = (name: string): HostedContainerModel => ({ name, url: `https://${name}.app` });

const worker = (name: string, day: number): RegisteredWorkerModel => ({
  created: new Date(2026, 0, day),
  id: `dp_${name}`,
  url: container(name).url,
});

describe(displayName, () => {
  const names = ['jobs', 'jobs-py'];

  test('keeps the newest version of each worker', () => {
    const { replaced, unregistered } = staleWorkers({
      hosted: ['jobs-9-1-aaaaaaa', 'jobs-10-1-bbbbbbb', 'jobs-py-9-1-aaaaaaa'].map(container),
      names,
      registered: [
        worker('jobs-9-1-aaaaaaa', 1),
        worker('jobs-10-1-bbbbbbb', 2),
        worker('jobs-py-9-1-aaaaaaa', 1),
      ],
    });
    expect(replaced).toStrictEqual([{ id: 'dp_jobs-9-1-aaaaaaa', name: 'jobs-9-1-aaaaaaa' }]);
    expect(unregistered).toStrictEqual([]);
  });

  test('only removes unregistered containers that it deployed', () => {
    const { replaced, unregistered } = staleWorkers({
      hosted: ['jobs-1-1-aaaaaaa', 'jobs-py-2-1-bbbbbbb', 'jobs-dashboard', 'website'].map(
        container,
      ),
      names,
      registered: [worker('jobs-1-1-aaaaaaa', 1), worker('jobs-v1', 2)],
    });
    expect(unregistered).toStrictEqual(['jobs-py-2-1-bbbbbbb']);
    expect(replaced).toStrictEqual([]);
  });
});
