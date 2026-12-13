import { requireOptionalNativeModule } from 'expo';

type MailPushModule = {
  start(title: string, text: string, channelName: string, stoppedText: string): boolean;
  stop(): void;
  kick(): void;
  isIgnoringBatteryOptimizations(): boolean;
  unifiedPushDistributors(): string[];
  unifiedPushEndpoint(): string | null;
  unifiedPushError(): string | null;
  registerUnifiedPush(): Promise<boolean>;
  unregisterUnifiedPush(): void;
};

export const MailPush = requireOptionalNativeModule<MailPushModule>('MailPush');
