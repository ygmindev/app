import { databaseConfig as configBase } from '@lib/config/database/database.base';
import { Utility } from '@lib/model/admin/Utility/Utility.entity';
import { Vendor } from '@lib/model/admin/Vendor/Vendor.entity';
import { LogMessage } from '@lib/model/logging/LogMessage/LogMessage.entity';
import { Job } from '@lib/model/orchestrator/Job/Job.entity';
import { Pipeline } from '@lib/model/orchestrator/Pipeline/Pipeline';
import { Workflow } from '@lib/model/orchestrator/Workflow/Workflow';
import { Dataset } from '@lib/model/quant/Dataset/Dataset.entity';
import { MarketCollectionRun } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRun.entity';
import { MarketDataPoint } from '@lib/model/quant/MarketDataPoint/MarketDataPoint.entity';
import { MarketRunSource } from '@lib/model/quant/MarketRunSource/MarketRunSource.entity';

export const databaseConfig = configBase.extend(() => ({
  entities: [
    Dataset,
    Job,
    LogMessage,
    MarketCollectionRun,
    MarketDataPoint,
    MarketRunSource,
    Pipeline,
    Utility,
    Vendor,
    Workflow,
  ],
}));
