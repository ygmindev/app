import { Table } from '@lib/frontend/data/components/Table/Table';
import { type TableFixtureRowModel } from '@lib/frontend/data/components/Table/Table.fixtures';
import {
  TABLE_FIXTURE_COLUMNS,
  TABLE_FIXTURE_DATA,
} from '@lib/frontend/data/components/Table/Table.fixtures';
import { type TablePropsModel } from '@lib/frontend/data/components/Table/Table.models';
import { press } from '@lib/frontend/test/utils/press/press';
import { render } from '@lib/frontend/test/utils/render/render';
import { waitForExpect } from '@lib/frontend/test/utils/waitForExpect/waitForExpect';
import { withTestComponent } from '@lib/frontend/test/utils/withTestComponent/withTestComponent';

const { Component, displayName, testID } = withTestComponent<TablePropsModel<TableFixtureRowModel>>(
  { defaultProps: { columns: TABLE_FIXTURE_COLUMNS, data: TABLE_FIXTURE_DATA }, target: Table },
);

describe(displayName, () => {
  test('works', async () => {
    const { findByTestId } = await render({ element: <Component /> });
    expect(await findByTestId(testID)).toBeTruthy();
  });

  test('row press', async () => {
    const handleRowPress = jest.fn();
    const { findByText } = await render({ element: <Component onRowPress={handleRowPress} /> });
    press(await findByText('string 1'));
    await waitForExpect(async () =>
      expect(handleRowPress).toHaveBeenCalledWith(TABLE_FIXTURE_DATA[1]),
    );
  });
});
