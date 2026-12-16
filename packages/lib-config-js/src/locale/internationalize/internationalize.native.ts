import { internationalizeConfig as configBase } from '@lib/config/locale/internationalize/internationalize.frontend';
import { getLocales } from 'expo-localization';
import { type Module } from 'i18next';

export const internationalizeConfig = configBase.extend(() => ({
  modules: [{ detect: () => getLocales()[0]?.languageTag, type: 'languageDetector' } as Module],
}));
