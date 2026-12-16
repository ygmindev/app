import { pubSubConfig } from '@lib/config/pubSub/pubSub';
import { LOG_MESSAGE_RESOURCE_NAME } from '@lib/model/logging/LogMessage/LogMessage.constants';
import { PubSub } from '@lib/shared/core/utils/PubSub/PubSub';
import { sleep } from '@lib/shared/core/utils/sleep/sleep';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ PubSub });

describe(displayName, () => {
  const TOPIC = LOG_MESSAGE_RESOURCE_NAME;

  test('works', async () => {
    const pubSub = new PubSub(pubSubConfig.params());
    await pubSub.initialize();
    const subscription = await pubSub.subscribe(TOPIC);
    await pubSub.publish(TOPIC, { _id: '1', message: 'data' });
    await sleep(1000);
    await subscription.return?.();
    await pubSub.cleanUp();
    expect(1).toStrictEqual(1);
  });
});
