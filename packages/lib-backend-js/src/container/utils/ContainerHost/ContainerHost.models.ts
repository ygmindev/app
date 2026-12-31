export type ContainerHostParamsModel = {
  /** `<user>@<address>` of the machine */
  host?: string;
};

export type ContainerHostDeployParamsModel = {
  cpu: number;

  environment: Record<string, string>;

  image: string;

  memory: number;

  name: string;
};

export type ContainerHostModel = {
  deploy(params: ContainerHostDeployParamsModel): Promise<void>;

  list(): Promise<Array<string>>;

  remove(name: string): Promise<void>;
};
