import { type SliceModel } from '@lib/frontend/state/state.models';

export type RouteHeaderModel = {
  title?: string;
};

// store path types are derived from this, so `object`/`Record` widen every store value
// eslint-disable-next-line @typescript-eslint/no-empty-object-type
export type RouteStateModel = {};

export type RouteReducerModel = SliceModel<RouteStateModel>;
