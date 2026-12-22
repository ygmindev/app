import { type SpecificationModel } from '@lib/shared/api/utils/Specification/Specification.models';
import { type AddressModel } from '@lib/shared/map/map.models';

export type DeliverySpecificationModel = SpecificationModel<DeliveryModel>;

export type DeliveryModel = {
  from: AddressModel;
  to: AddressModel;
};
