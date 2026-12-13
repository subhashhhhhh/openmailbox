package expo.modules.mailpush

import org.unifiedpush.android.connector.FailedReason
import org.unifiedpush.android.connector.PushService
import org.unifiedpush.android.connector.data.PushEndpoint
import org.unifiedpush.android.connector.data.PushMessage

/**
 * Receives UnifiedPush events (for example from the ntfy app). A message carries no mail data: it only
 * tells the app that new mail is waiting, and the app then fetches it from the IMAP server itself.
 */
class UnifiedPushService : PushService() {
  override fun onNewEndpoint(endpoint: PushEndpoint, instance: String) {
    UnifiedPushPreferences.setEndpoint(this, endpoint.url)
  }

  override fun onMessage(message: PushMessage, instance: String) {
    WakeTaskService.start(this)
  }

  override fun onRegistrationFailed(reason: FailedReason, instance: String) {
    UnifiedPushPreferences.setEndpoint(this, null)
    UnifiedPushPreferences.setError(this, reason.name)
  }

  override fun onUnregistered(instance: String) {
    UnifiedPushPreferences.setEndpoint(this, null)
  }
}
