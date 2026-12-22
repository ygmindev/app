import { TestEnvironment } from 'jest-environment-jsdom';

// Globals that both browsers and Node provide, but jsdom does not expose
const GLOBALS = [
  'BroadcastChannel',
  'fetch',
  'Headers',
  'MessageChannel',
  'MessagePort',
  'ReadableStream',
  'Request',
  'Response',
  'structuredClone',
  'TextDecoder',
  'TextDecoderStream',
  'TextEncoder',
  'TextEncoderStream',
  'TransformStream',
  'Uint8Array',
  'WritableStream',
] as const;

// jsdom has no layout, so observers never report anything
class Observer {
  disconnect(): void {}
  observe(): void {}
  takeRecords(): Array<never> {
    return [];
  }
  unobserve(): void {}
}

export default class WebEnvironment extends TestEnvironment {
  async setup(): Promise<void> {
    await super.setup();
    GLOBALS.forEach((key) => {
      Object.defineProperty(this.global, key, {
        configurable: true,
        value: globalThis[key],
        writable: true,
      });
    });
    // Normally inlined by `babel-preset-expo`
    Object.assign(this.global.process.env, { EXPO_OS: 'web' });
    Object.assign(this.global, { IntersectionObserver: Observer, ResizeObserver: Observer });
    this.global.matchMedia = ((media: string) => ({
      addEventListener: () => undefined,
      addListener: () => undefined,
      dispatchEvent: () => false,
      matches: false,
      media,
      onchange: null,
      removeEventListener: () => undefined,
      removeListener: () => undefined,
    })) as typeof this.global.matchMedia;
  }
}
