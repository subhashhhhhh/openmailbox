package expo.modules.mailpush

import android.content.Context

internal object UnifiedPushPreferences {
  private fun preferences(context: Context) = context.getSharedPreferences("mail-push-unifiedpush", Context.MODE_PRIVATE)

  fun setEndpoint(context: Context, endpoint: String?) {
    preferences(context).edit().putString("endpoint", endpoint).remove("error").apply()
  }

  fun endpoint(context: Context): String? = preferences(context).getString("endpoint", null)

  fun setError(context: Context, error: String) {
    preferences(context).edit().putString("error", error).apply()
  }

  fun error(context: Context): String? = preferences(context).getString("error", null)
}
