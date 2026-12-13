package expo.modules.mailpush

import android.content.Context
import android.content.Intent
import android.os.Handler
import android.os.Looper
import android.os.PowerManager
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.Promise
import expo.modules.kotlin.modules.ModuleDefinition
import org.unifiedpush.android.connector.UnifiedPush

class MailPushModule : Module() {
  private val applicationContext: Context
    get() = requireNotNull(appContext.reactContext).applicationContext

  override fun definition() = ModuleDefinition {
    Name("MailPush")

    Function("start") { title: String, text: String, channelName: String, stoppedText: String ->
      PushPreferences.enable(applicationContext, title, text, channelName, stoppedText)
      PushService.start(applicationContext)
    }

    Function("stop") {
      PushPreferences.disable(applicationContext)
      PushAlarmReceiver.cancel(applicationContext)
      applicationContext.stopService(Intent(applicationContext, PushService::class.java))
    }

    Function("kick") {
      val serviceContext = applicationContext
      Handler(Looper.getMainLooper()).postDelayed({ PushTaskService.start(serviceContext) }, KICK_DELAY_MS)
    }

    Function("unifiedPushDistributors") {
      UnifiedPush.getDistributors(applicationContext)
    }

    Function("unifiedPushEndpoint") {
      UnifiedPushPreferences.endpoint(applicationContext)
    }

    Function("unifiedPushError") {
      UnifiedPushPreferences.error(applicationContext)
    }

    AsyncFunction("registerUnifiedPush") { promise: Promise ->
      val context = applicationContext
      val activity = appContext.currentActivity
      val register = { picked: Boolean ->
        if (!picked) {
          UnifiedPush.getDistributors(context).firstOrNull()?.let { distributor -> UnifiedPush.saveDistributor(context, distributor) }
        }
        if (UnifiedPush.getSavedDistributor(context) != null) {
          UnifiedPush.register(context)
          promise.resolve(true)
        } else {
          promise.resolve(false)
        }
      }
      if (UnifiedPush.getAckDistributor(context) != null || activity == null) {
        register(UnifiedPush.getAckDistributor(context) != null)
      } else {
        Handler(Looper.getMainLooper()).post {
          UnifiedPush.tryUseCurrentOrDefaultDistributor(activity) { picked -> register(picked) }
        }
      }
    }

    Function("unregisterUnifiedPush") {
      if (UnifiedPush.getSavedDistributor(applicationContext) != null) {
        try {
          UnifiedPush.unregister(applicationContext)
        } catch (_: RuntimeException) {
        }
      }
      UnifiedPushPreferences.setEndpoint(applicationContext, null)
    }

    Function("isIgnoringBatteryOptimizations") {
      applicationContext.getSystemService(PowerManager::class.java).isIgnoringBatteryOptimizations(applicationContext.packageName)
    }
  }

  companion object {
    private const val KICK_DELAY_MS = 2_000L
  }
}
