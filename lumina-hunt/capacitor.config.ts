import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  // TODO: App Store Connect で登録する Bundle ID に差し替えてください。
  appId: 'com.example.luminahunt',
  appName: 'ルミナ・ハント',
  webDir: 'dist',
  ios: {
    // 端末の暗い配色に合わせ、Webビューの背景も暗色で固定する
    backgroundColor: '#0d1017',
    contentInset: 'never',
    limitsNavigationsToAppBoundDomains: true,
  },
  server: {
    androidScheme: 'https',
  },
};

export default config;
