export type WaitForParamsModel = {
  interval?: number;
  timeout?: number;
  condition(): boolean | Promise<boolean>;
};
