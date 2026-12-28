import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';
import { DatasetDetailsPage } from '@lib/frontend/quant/pages/DatasetDetailsPage/DatasetDetailsPage';
import { type DatasetDetailsPagePropsModel } from '@lib/frontend/quant/pages/DatasetDetailsPage/DatasetDetailsPage.models';

export const props: LibraryPropsModel<DatasetDetailsPagePropsModel> = {
  Component: DatasetDetailsPage,
  defaultProps: {},
  variants: [],
};
