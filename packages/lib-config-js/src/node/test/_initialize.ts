import 'core-js';
import 'raf/polyfill';
import { MetadataStorage } from '@mikro-orm/mongodb';
import { toMatchImageSnapshot } from 'jest-image-snapshot';

jest.restoreAllMocks();

expect.extend({ toMatchImageSnapshot });

MetadataStorage.clear();

// `.env.base` (Firebase) is gitignored; `Root` → `AuthProvider` calls getAuth at import.
process.env.APP_FIREBASE_API_KEY ??= 'test-api-key';
process.env.APP_FIREBASE_APP_ID ??= '1:000000000000:web:test';
process.env.APP_FIREBASE_AUTH_DOMAIN ??= 'test.firebaseapp.com';
process.env.APP_FIREBASE_MEASUREMENT_ID ??= 'G-TEST';
process.env.APP_FIREBASE_PROJECT_ID ??= 'test';
process.env.APP_FIREBASE_SENDER_ID ??= '000000000000';
process.env.APP_FIREBASE_STORAGE_BUCKET ??= 'test.appspot.com';
