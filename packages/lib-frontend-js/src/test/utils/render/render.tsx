import { internationalizeConfig } from '@lib/config/locale/internationalize/internationalize';
import { type FCModel } from '@lib/frontend/core/core.models';
import { Root } from '@lib/frontend/root/containers/Root/Root';
import { _render } from '@lib/frontend/test/utils/render/_render';
import {
  type RenderModel,
  type RenderParamsModel,
} from '@lib/frontend/test/utils/render/render.models';
import { LOCALE } from '@lib/shared/locale/locale.constants';

export const render = async (params: RenderParamsModel): Promise<RenderModel> => {
  const i18n = internationalizeConfig.config();
  const Page: FCModel = () => params.element;
  return _render({
    ...params,
    Wrapper: () => (
      <Root
        context={{ [LOCALE]: { i18n, lang: i18n.language } }}
        routes={[{ element: <Page />, pathname: '/' }]}
      />
    ),
  });
};
