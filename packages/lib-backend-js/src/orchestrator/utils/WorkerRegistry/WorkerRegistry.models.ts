export type WorkerRegistryParamsModel = {
  token?: string;

  url?: string;
};

export type RegisteredWorkerModel = {
  created: Date;

  id: string;

  name: string;
};

export type WorkerRegistryModel = {
  isDrained(id: string): Promise<boolean>;

  list(): Promise<Array<RegisteredWorkerModel>>;

  register(name: string): Promise<void>;

  remove(id: string): Promise<void>;
};
