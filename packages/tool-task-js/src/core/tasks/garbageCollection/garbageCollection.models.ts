export type GarbageCollectionParamsModel = {
  /** package names to clean; the whole monorepo when omitted */
  apps?: Array<string> | string;
};

export type GarbageCollectionModel = {
  roots: Array<string>;
};
