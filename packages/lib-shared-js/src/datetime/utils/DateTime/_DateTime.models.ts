import { type TZDate } from '@date-fns/tz';
import { type DateTimeOptionsModel } from '@lib/shared/datetime/utils/DateTime/DateTime.models';

export type _DateTimeParamsModel =
  | [
      value?:
        | {
            day?: number;
            hour?: number;
            millisecond?: number;
            minute?: number;
            month?: number;
            second?: number;
            year?: number;
          }
        | Date
        | number,
      options?: DateTimeOptionsModel & { format: never },
    ]
  | [value?: string, options?: DateTimeOptionsModel & { format?: string }];

export type _DateTimeModel = TZDate & {
  format(format?: string, options?: DateTimeOptionsModel): string;
  isValid(): boolean;
  get tz(): string;
  set tz(value: string);
};
