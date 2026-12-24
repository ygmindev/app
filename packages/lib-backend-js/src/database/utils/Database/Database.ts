import { _Database } from '@lib/backend/database/utils/Database/_Database';
import { type DatabaseModel } from '@lib/backend/database/utils/Database/Database.models';
import { assertTestDatabase } from '@lib/backend/test/utils/assertTestDatabase/assertTestDatabase';
import { redactUri } from '@lib/shared/http/utils/redactUri/redactUri';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';

export class Database extends _Database implements DatabaseModel {
  async onCleanUp(): Promise<void> {
    if (await this.isConnected()) {
      logger.progress(`Closing connection ${this.uri}`);
      await super.onCleanUp();
    }
  }

  async onInitialize(): Promise<void> {
    assertTestDatabase(this.config.clientUrl);
    if (await this.isConnected()) {
      logger.info(`Reusing connection ${this.uri}`);
    } else {
      logger.progress(`Connecting ${this.uri}`);
      await super.onInitialize();
      logger.success(`Connected to ${this.uri}`);
    }
  }

  protected get uri(): string {
    return redactUri(this.config.clientUrl);
  }
}
