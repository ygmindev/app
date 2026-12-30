import { navigationRef } from '@lib/frontend/route/containers/Router/_Router.base';
import {
  type _UseRouterModel,
  type IsActiveParamsModel,
} from '@lib/frontend/route/hooks/useRouter/_useRouter.models';
import { type LocationModel, type LocationParamsModel } from '@lib/frontend/route/route.models';
import { trimPathname } from '@lib/frontend/route/utils/trimPathname/trimPathname';
import { waitFor } from '@lib/shared/core/utils/waitFor/waitFor';
import {
  CommonActions,
  type NavigationAction,
  type NavigationState,
  StackActions,
  useIsFocused,
  useNavigation,
  useNavigationState,
  useRoute,
} from '@react-navigation/native';
import trimStart from 'lodash/trimStart';
import { useCallback } from 'react';

const getPushAction = (rootName: string, rootParams: Record<string, unknown>): NavigationAction => {
  let name = rootName;
  let params = rootParams;
  let target: string | undefined;
  let state = navigationRef.current?.getRootState() as NavigationState | undefined;
  while (state) {
    const focused: NavigationState['routes'][number] = state.routes[state.index];
    const child = focused.state as NavigationState | undefined;
    if (focused.name === name && child?.key && typeof params.screen === 'string') {
      name = params.screen;
      params = (params.params ?? {}) as Record<string, unknown>;
      target = child.key;
    }
    state = child;
  }
  return { ...StackActions.push(name, params), target };
};

export const _useRouter = <TType extends unknown>(): _UseRouterModel<TType> => {
  const navigation = useNavigation();

  const activeChild = useNavigationState((state) => {
    if (!state) return null;
    const currentState = state;
    let active = currentState.routes[currentState.index ?? 0];
    while (active?.state || (active as unknown as NavigationState)?.routes) {
      const child = (active.state || active) as unknown as NavigationState;
      const childIndex = child.index ?? 0;
      if (!child.routes || !child.routes[childIndex]) break;
      active = child.routes[childIndex];
    }
    return active;
  });

  const route = useRoute();
  const isFocused = useIsFocused();

  const getNestedPathname = useCallback(
    (to: string, params: Record<string, unknown> = {}): [string, Record<string, unknown>] => {
      if (to.startsWith('#')) {
        return ['/', { ...params, hash: trimStart(to, '#') }];
      }
      if (to.includes(':')) return [to, params];
      const fromParts = activeChild?.name?.split('/').filter(Boolean) ?? [];
      const toParts = to.split('/').filter(Boolean);
      if (toParts.length === 0) return ['/', params];

      const root = trimPathname(toParts[0]);
      if (toParts.length === 1) return [root, params];
      const fromDepth = Math.max(1, fromParts.length);

      const buildNested = (depth: number): Record<string, unknown> => {
        const screen = trimPathname(toParts.slice(0, depth + 1).join('/'));
        if (depth >= fromDepth - 1 || depth >= toParts.length - 1) {
          return { params, screen };
        }
        return { params: buildNested(depth + 1), screen };
      };
      return [root, buildNested(1)];
    },
    [activeChild],
  );

  const isActive = ({ from, isExact = false, pathname }: IsActiveParamsModel = {}): boolean => {
    const current = from ?? activeChild?.name;
    const isMatch = current === pathname;
    return isExact ? isMatch : isMatch || (current?.startsWith(pathname ?? '') ?? false);
  };

  const navigateHash = (pathname: string, params?: Record<string, unknown>): void => {
    void waitFor({ condition: () => navigationRef.isReady() }).then(() => {
      const [rootName, nestedPayload] = getNestedPathname(pathname, params) as [string, object];
      (
        navigationRef.current as unknown as { navigate(name: string, params: object): void }
      )?.navigate(rootName, nestedPayload);
    });
  };

  return {
    back: () => {
      if (navigation.canGoBack()) {
        navigation.goBack();
      }
    },

    isActive: (params) => {
      if (!params.pathname) return isFocused;
      return isActive(params);
    },

    isMounted: isFocused,

    location: {
      params: {
        ...(((route.params as Record<string, unknown>)?.screen
          ? (route.params as Record<string, unknown>)?.params
          : route.params) as TType & LocationParamsModel),
        ...(activeChild?.params ?? {}),
      },
      pathname: route.name ?? '',
    },

    push: <TTypeNext,>({ params, pathname }: LocationModel<TTypeNext>) => {
      if (pathname.startsWith('#')) {
        navigateHash(pathname, params as Record<string, unknown>);
        return;
      }
      void waitFor({ condition: () => navigationRef.isReady() }).then(() => {
        const [rootName, nestedPayload] = getNestedPathname(pathname, params);
        navigationRef.current?.dispatch(getPushAction(rootName, nestedPayload));
      });
    },

    replace: <TTypeNext,>({ params, pathname }: LocationModel<TTypeNext>) => {
      if (pathname.startsWith('#')) {
        navigateHash(pathname, params as Record<string, unknown>);
        return;
      }

      const state = navigation.getState();
      const current = state?.routes[state.index ?? 0];
      const currentParams = (current?.params ?? {}) as LocationParamsModel;
      if (current && 'hash' in currentParams) {
        const { hash: _hash, ...rest } = currentParams;
        navigation.dispatch(CommonActions.replaceParams(rest));
      }

      if (current && trimPathname(pathname || '/') === trimPathname(current.name || '/')) {
        return;
      }

      void waitFor({ condition: () => navigationRef.isReady() }).then(() => {
        const { hash: _hash, ...rest } = (params ?? {}) as LocationParamsModel;
        const [rootName, nestedPayload] = getNestedPathname(pathname, rest) as [string, object];
        navigationRef.current?.dispatch(StackActions.replace(rootName, nestedPayload));
      });
    },
  };
};
