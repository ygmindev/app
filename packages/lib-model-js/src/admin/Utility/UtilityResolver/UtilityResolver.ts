import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { withResolver } from '@lib/backend/http/utils/withResolver/withResolver';
import { createEmbeddedResourceResolver } from '@lib/backend/resource/utils/createEmbeddedResourceResolver/createEmbeddedResourceResolver';
import { UTILITY_RESOURCE_NAME } from '@lib/model/admin/Utility/Utility.constants';
import { Utility } from '@lib/model/admin/Utility/Utility.entity';
import { type UtilityModel } from '@lib/model/admin/Utility/Utility.models';
import { UtilityImplementation } from '@lib/model/admin/Utility/UtilityImplementation/UtilityImplementation';
import { type UtilityResolverModel } from '@lib/model/admin/Utility/UtilityResolver/UtilityResolver.models';
import { Vendor } from '@lib/model/admin/Vendor/Vendor.entity';
import { type VendorModel } from '@lib/model/admin/Vendor/Vendor.models';

@withContainer()
@withResolver({ Resource: () => Utility })
export class UtilityResolver
  extends createEmbeddedResourceResolver<UtilityModel, VendorModel>({
    name: UTILITY_RESOURCE_NAME,
    Resource: () => Utility,
    ResourceImplementation: UtilityImplementation,
    RootResource: () => Vendor,
  })
  implements UtilityResolverModel {}
