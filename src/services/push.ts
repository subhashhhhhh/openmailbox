import { AppState, Platform } from 'react-native';
import * as BackgroundTask from 'expo-background-task';

import { MailPush } from '../../modules/mail-push';
import { boot } from '@/core/boot';
import { mailCore } from '@/core/mailCore';
import i18n from '@/utils/i18n';

import { BACKGROUND_CHECK_TASK, registerBackgroundCheck, runBackgroundCheck } from './backgroundCheck';

export type PushMode = 'off' | 'service' | 'unifiedpush';

export async function syncPush(mode: PushMode): Promise<void> {
  if (Platform.OS !== 'android' || !MailPush) {
    await registerBackgroundCheck();
    return;
  }
  if (mode !== 'unifiedpush') MailPush.unregisterUnifiedPush();
  if (mode === 'service') {
    MailPush.start(
      i18n.t('notifications.pushTitle'),
      i18n.t('notifications.pushText'),
      i18n.t('notifications.channelPush'),
      i18n.t('notifications.pushStopped'),
    );
    mailCore().setBackgroundWatch(true);
    await BackgroundTask.unregisterTaskAsync(BACKGROUND_CHECK_TASK).catch(() => undefined);
    return;
  }
  MailPush.stop();
  mailCore().setBackgroundWatch(false);
  // The periodic check stays on as a safety net if the push relay or distributor is down.
  await registerBackgroundCheck();
  if (mode === 'unifiedpush') await MailPush.registerUnifiedPush().catch(() => false);
}

export function unifiedPushAvailable(): boolean {
  return Platform.OS === 'android' && !!MailPush && MailPush.unifiedPushDistributors().length > 0;
}

export async function runPushTask(): Promise<void> {
  await boot();
  mailCore().setBackgroundWatch(true);
  if (AppState.currentState !== 'active') await runBackgroundCheck();
}

/** Runs after a UnifiedPush wake-up: one check, no long-lived IMAP connection. */
export async function runWakeTask(): Promise<void> {
  if (AppState.currentState === 'active') return;
  await runBackgroundCheck();
}
