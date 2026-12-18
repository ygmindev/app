import { useRouter as useRouterBase } from '@lib/frontend/route/hooks/useRouter/useRouter.base';
import { type UseRouterModel } from '@lib/frontend/route/hooks/useRouter/useRouter.models';
import { useUrl } from '@lib/frontend/route/hooks/useUrl/useUrl';
import { type LocationModel } from '@lib/frontend/route/route.models';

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
      pathname.startsWith('#') ? setHash(pathname) : push(pathname);
      router.push({ params, pathname });
    },

    replace: <TTypeNext = undefined,>({ params, pathname }: LocationModel<TTypeNext>) => {
      if (pathname.startsWith('#')) {
        setHash(pathname);
      } else {
        setHash(undefined);
        pathname && replace(pathname);
      }
      router.replace({ params, pathname });
    },
  };
};
