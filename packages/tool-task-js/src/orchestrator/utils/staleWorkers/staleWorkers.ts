import {
  type StaleWorkersModel,
  type StaleWorkersParamsModel,
} from '@tool/task/orchestrator/utils/staleWorkers/staleWorkers.models';

export const WORKER_VERSION = /^\d+-\d+-[0-9a-f]{7,40}$/;

const isVersionOf = (value: string, name: string): boolean =>
  value.startsWith(`${name}-`) && WORKER_VERSION.test(value.slice(name.length + 1));

export const staleWorkers = ({
  hosted,
  names,
  registered,
}: StaleWorkersParamsModel): StaleWorkersModel => {
  const registeredByUrl = new Map(registered.map((v) => [v.url, v]));
  const versions = names.map((name) => hosted.filter((v) => isVersionOf(v.name, name)));
  return {
    replaced: versions.flatMap((v) =>
      v
        .flatMap(({ name, url }) => {
          const worker = registeredByUrl.get(url);
          return worker ? [{ created: worker.created, id: worker.id, name }] : [];
        })
        .sort((a, b) => b.created.getTime() - a.created.getTime())
        .slice(1)
        .map(({ id, name }) => ({ id, name })),
    ),
    unregistered: versions
      .flat()
      .filter(({ url }) => !registeredByUrl.has(url))
      .map(({ name }) => name),
  };
};
