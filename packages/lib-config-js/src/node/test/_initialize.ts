import 'core-js';
import 'raf/polyfill';
import { MetadataStorage } from '@mikro-orm/mongodb';
import { toMatchImageSnapshot } from 'jest-image-snapshot';

jest.restoreAllMocks();

expect.extend({ toMatchImageSnapshot });

MetadataStorage.clear();
