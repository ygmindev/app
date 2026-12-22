import { type EmptyObjectModel } from '@lib/shared/core/core.models';
import { type OnBeforePrerenderStartAsync } from 'vike/types';

export type _PreparePrerenderParamsModel = {
  pages: Array<{ pathname: string; getContext?(): Promise<EmptyObjectModel> }>;
};

export type _PreparePrerenderModel = OnBeforePrerenderStartAsync;
