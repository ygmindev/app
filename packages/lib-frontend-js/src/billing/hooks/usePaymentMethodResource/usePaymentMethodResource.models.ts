import { type PaymentInputModel } from '@lib/model/billing/PaymentInput/PaymentInput.models';
import { type PaymentMethodModel } from '@lib/model/billing/PaymentMethod/PaymentMethod.models';
import { type IdInputModel } from '@lib/model/resource/IdInput/IdInput.models';
import { type PartialArrayModel } from '@lib/shared/core/core.models';

export type UsePaymentMethodResourceModel = {
  createToken(input: PaymentInputModel): Promise<string>;
  getAll(): Promise<PartialArrayModel<PaymentMethodModel>>;
  removeToken(input: IdInputModel): Promise<boolean>;
};
