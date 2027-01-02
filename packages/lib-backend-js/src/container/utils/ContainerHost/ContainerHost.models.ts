export type ContainerHostParamsModel = {
  project?: string;

  region?: string;
};

export type ContainerHostDeployParamsModel = {
  /** number of requests that one container handles at a time */
  concurrency: number;

  cpu: number;

  environment: Record<string, string>;

  image: string;

  /** in MB */
  memory: number;

  name: string;
};

export type HostedContainerModel = {
  name: string;

  url: string;
};

export type ContainerHostModel = {
  /** returns the address of the container */
  deploy(params: ContainerHostDeployParamsModel): Promise<string>;

  list(): Promise<Array<HostedContainerModel>>;

  remove(name: string): Promise<void>;
};
