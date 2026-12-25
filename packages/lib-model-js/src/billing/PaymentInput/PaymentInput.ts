import { ProductItem } from '@lib/backend/commerce/utils/ProductItem/ProductItem';
import { withEntity } from '@lib/backend/resource/utils/withEntity/withEntity';
import { withField } from '@lib/backend/resource/utils/withField/withField';
import { PAYMENT_INPUT } from '@lib/model/billing/PaymentInput/PaymentInput.constants';
import { type PaymentInputModel } from '@lib/model/billing/PaymentInput/PaymentInput.models';
import { type ProductItemModel } from '@lib/model/commerce/ProductItem/ProductItem.models';
import { type PartialArrayModel } from '@lib/shared/core/core.models';
@withEntity({ name: PAYMENT_INPUT })
export class PaymentInput implements PaymentInputModel {
  @withField({ isOptional: true })
  paymentMethodId?: string;

  @withField({ isArray: true, isOptional: true, Resource: () => ProductItem })
  products?: PartialArrayModel<ProductItemModel>;
}
