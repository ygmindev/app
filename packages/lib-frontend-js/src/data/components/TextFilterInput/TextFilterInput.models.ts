import { type TextInputPropsModel } from '@lib/frontend/data/components/TextInput/TextInput.models';
import { type InputRefModel } from '@lib/frontend/data/data.models';
import { type FILTER_CONDITION } from '@lib/model/resource/Filter/Filter.constants';

export type TextFilterInputPropsModel = TextInputPropsModel & {
  condition?: FILTER_CONDITION;
  defaultCondition?: FILTER_CONDITION;
  isValueOnly?: boolean;
  onConditionChange?(value: FILTER_CONDITION): void;
};

export type TextFilterInputRefModel = InputRefModel;
