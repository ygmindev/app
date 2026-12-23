export type TrackCommandParamsModel = {
  command: string;

  name: string;

  root: string;
};

export type TrackCommandModel = {
  isSuccess: boolean;
};

export type GetRunMetaModel = {
  runUrl?: string;

  trigger: string;
};
