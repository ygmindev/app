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
  const registeredNames = new Set(registered.map((v) => v.name));
  return {
    replaced: names.flatMap((name) =>
      registered
        .filter((v) => isVersionOf(v.name, name))
        .sort((a, b) => b.created.getTime() - a.created.getTime())
        .slice(1),
    ),
    unregistered: hosted.filter(
      (v) => !registeredNames.has(v) && names.some((name) => isVersionOf(v, name)),
    ),
  };
};
