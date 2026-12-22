export type _UseTranslationParamsModel = Array<string>;

export type _UseTranslationModel = {
  currentLanguage: string;
  isInitialized: boolean;
  currentLanguageSet(value?: string): Promise<void>;
  t<TParams = undefined>(key: string, params?: TParams): string;
};
