import { DatasetDetailsPage } from '@lib/frontend/quant/pages/DatasetDetailsPage/DatasetDetailsPage';
import { type DatasetDetailsPagePropsModel } from '@lib/frontend/quant/pages/DatasetDetailsPage/DatasetDetailsPage.models';
import { render } from '@lib/frontend/test/utils/render/render';
import { withTestComponent } from '@lib/frontend/test/utils/withTestComponent/withTestComponent';

const { Component, displayName, testID } = withTestComponent<DatasetDetailsPagePropsModel>({
  target: DatasetDetailsPage,
});

describe(displayName, () => {
  test('works', async () => {
    const { findByTestId } = await render({ element: <Component /> });
    expect(await findByTestId(testID)).toBeTruthy();
  });
});
