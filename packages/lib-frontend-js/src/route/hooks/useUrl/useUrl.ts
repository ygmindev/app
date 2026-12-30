import { type UseUrlModel } from '@lib/frontend/route/hooks/useUrl/useUrl.models';
import { trimPathname } from '@lib/frontend/route/utils/trimPathname/trimPathname';

export const useUrl = (): UseUrlModel => {
  const replace = (params: string): void => {
    const { href, origin } = window.location;
    const current = trimPathname(href.replace(origin, ''));
    const to = trimPathname(params);
    if (current === to) {
      return;
    }
    window.history.replaceState(null, '', to);
  };

  return {
    hash: window.location.hash?.replace('#', ''),
    replace,
  };
};
