import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { createEntityResourceImplementation } from '@lib/backend/resource/utils/createEntityResourceImplementation/createEntityResourceImplementation';
import { VENDOR_RESOURCE_NAME } from '@lib/model/admin/Vendor/Vendor.constants';
import { Vendor } from '@lib/model/admin/Vendor/Vendor.entity';
import { type VendorModel } from '@lib/model/admin/Vendor/Vendor.models';
import { type VendorImplementationModel } from '@lib/model/admin/Vendor/VendorImplementation/VendorImplementation.models';

@withContainer()
export class VendorImplementation
  extends createEntityResourceImplementation<VendorModel>({
    name: VENDOR_RESOURCE_NAME,
    Resource: Vendor,
  })
  implements VendorImplementationModel {}
