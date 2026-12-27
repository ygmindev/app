import 'core-js';
import 'raf/polyfill';
import { MetadataStorage } from '@mikro-orm/mongodb';
import { toMatchImageSnapshot } from 'jest-image-snapshot';

jest.restoreAllMocks();

expect.extend({ toMatchImageSnapshot });

MetadataStorage.clear();

// `.env.base` (Firebase) is gitignored; `Root` → `AuthProvider` calls getAuth at import.
const FIREBASE_TEST_ENV = {
  APP_FIREBASE_API_KEY: 'test-api-key',
  APP_FIREBASE_APP_ID: '1:000000000000:web:test',
  APP_FIREBASE_AUTH_DOMAIN: 'test.firebaseapp.com',
  APP_FIREBASE_MEASUREMENT_ID: 'G-TEST',
  APP_FIREBASE_PROJECT_ID: 'test',
  APP_FIREBASE_SENDER_ID: '000000000000',
  APP_FIREBASE_STORAGE_BUCKET: 'test.appspot.com',
} as const;

Object.entries(FIREBASE_TEST_ENV).forEach(([key, value]) => {
  if (!process.env[key]) {
    process.env[key] = value;
  }
});
