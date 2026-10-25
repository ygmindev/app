import { useRouter as useRouterBase } from '@lib/frontend/route/hooks/useRouter/useRouter.base';
import { type UseRouterModel } from '@lib/frontend/route/hooks/useRouter/useRouter.models';
import { useUrl } from '@lib/frontend/route/hooks/useUrl/useUrl';
import { type LocationModel, type LocationParamsModel } from '@lib/frontend/route/route.models';

const setHash = (hash?: string): void => {
  const { pathname, search } = window.location;
  const fragment = hash ? `#${hash.replace(/^#/, '')}` : '';
  const next = `${pathname}${search}${fragment}`;
  if (`${pathname}${search}${window.location.hash}` === next) {
    return;
  }
  window.history.replaceState(window.history.state, '', next);
};

export const useRouter = <TType extends unknown>(): UseRouterModel<TType> => {
  const router = useRouterBase<TType>();
  const { push, replace } = useUrl();
  return {
    ...router,

    push: <TTypeNext = undefined,>({ params, pathname }: LocationModel<TTypeNext>) => {
      pathname.startsWith('#') && setHash(pathname);
      router.push({ params, pathname });
      !pathname.startsWith('#') && push(pathname);
    },

    replace: <TTypeNext = undefined,>({ params, pathname }: LocationModel<TTypeNext>) => {
      const isHash = pathname.startsWith('#');
      const clearHash =
        !isHash &&
        params != null &&
        'hash' in params &&
        (params as LocationParamsModel).hash == null;
      if (isHash) {
        setHash(pathname);
      } else if (clearHash) {
        setHash(undefined);
      }
      router.replace({ params, pathname });
      if (!isHash && !clearHash) {
        replace(pathname);
      }
    },
  };
};
