package uts.sdk.modules.zoroFloat

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.SystemClock
import android.provider.Settings
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.ViewConfiguration
import android.view.WindowManager
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.util.concurrent.Executors
import kotlin.math.roundToInt

/**
 * 系统悬浮窗桌宠。动画在前台服务里播放，退出界面后仍然留在其他应用上面。
 * 包名必须是 uts.sdk.modules.zoroFloat，和插件 id「zoro-float」对应。
 */
object PetFloat {
    const val PREFS = "zoro_pet"

    @Volatile
    var speechOn: Boolean = false

    fun show(context: Context) {
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && !Settings.canDrawOverlays(context)) {
                setError(
                    context,
                    "系统仍认为没有悬浮窗权限。请到应用详情打开「显示在其他应用上层」，把应用划掉后重新打开再试。"
                )
                return
            }
            prefs(context).edit().putBoolean("pet_enabled", true).putString("last_error", "").commit()
            start(context, Intent(context, PetFloatService::class.java).setAction(PetFloatService.ACTION_SHOW))
        } catch (error: Throwable) {
            val missing = (error.message ?: "").contains("not found", ignoreCase = true)
            val hint = if (missing || error is IllegalArgumentException) {
                "安装包里没有桌宠服务。请用 HBuilderX「发行 → 原生App-云打包」或自定义调试基座，不要用标准基座运行。"
            } else {
                ""
            }
            setError(context, "启动失败：${error.javaClass.simpleName} ${error.message ?: ""} $hint".trim())
        }
    }

    fun hide(context: Context) {
        prefs(context).edit().putBoolean("pet_enabled", false).apply()
        start(context, Intent(context, PetFloatService::class.java).setAction(PetFloatService.ACTION_HIDE))
    }

    fun play(context: Context, name: String) {
        val service = PetFloatService.instance
        if (service != null && service.visible) {
            service.handler.post { service.playOnce(name) }
        }
    }

    fun setTalking(on: Boolean) {
        speechOn = on
    }

    fun setRandomEnabled(context: Context, on: Boolean) {
        prefs(context).edit().putBoolean("random_enabled", on).apply()
        PetFloatService.instance?.let { service ->
            service.handler.post {
                service.randomEnabled = on
                service.refreshLabels()
            }
        }
    }

    fun getRandomEnabled(context: Context): Boolean {
        return prefs(context).getBoolean("random_enabled", true)
    }

    fun canDraw(context: Context): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            Settings.canDrawOverlays(context)
        } else {
            true
        }
    }

    fun openOverlaySettings(context: Context) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.M) return
        val intent = Intent(
            Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
            Uri.parse("package:${context.packageName}")
        )
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        context.startActivity(intent)
    }

    fun isShowing(): Boolean {
        val service = PetFloatService.instance
        return service != null && service.visible
    }

    fun getLastError(context: Context): String {
        return prefs(context).getString("last_error", "") ?: ""
    }

    fun setError(context: Context, message: String) {
        prefs(context).edit().putString("last_error", message).commit()
    }

    private fun prefs(context: Context) =
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    private fun start(context: Context, intent: Intent) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            context.startForegroundService(intent)
        } else {
            context.startService(intent)
        }
    }
}

class PetFloatService : Service() {
    lateinit var handler: Handler
    var visible = false
    var randomEnabled = true

    private val loader = Executors.newSingleThreadExecutor { runnable ->
        Thread(runnable, "zoro-frames")
    }
    private lateinit var wm: WindowManager
    private lateinit var params: WindowManager.LayoutParams
    private lateinit var root: LinearLayout
    private lateinit var menuCard: LinearLayout
    private lateinit var menuClip: FrameLayout
    private lateinit var menuScroll: ScrollView
    private lateinit var menu: LinearLayout
    private lateinit var menuThumb: View
    private lateinit var menuHint: TextView
    private lateinit var image: ImageView
    private lateinit var badge: TextView
    private lateinit var randomButton: TextView
    private lateinit var pauseButton: TextView

    private val kept = HashMap<String, List<Bitmap>>()
    private var frames: List<Bitmap> = emptyList()
    private var clip = ""
    private var frameIndex = 0
    private var once: String? = null
    private var loading = false
    private var genId = 0
    private var alive = true
    private var ticking = false
    private var rotating = false
    private var turnLoading = false
    private var angle = 0f
    private var lastRotateX = 0f
    private var dragging = false
    private var menuShown = false
    private var menuAdded = false
    private var animating = true
    private var foreground = false
    private var nextRandomAt = 0L
    private var lastRandom: String? = null
    private var downX = 0f
    private var downY = 0f
    private var startX = 0
    private var startY = 0
    private var moved = false
    private var longPressed = false
    private var lastTap = 0L
    private var menuDownRawY = 0f
    private var menuLastRawY = 0f
    private var menuTouchMoved = false
    private var menuContentH = 0
    private var menuViewport = 0
    private var pressedItem: TextView? = null
    private var appliedW = -1
    private var appliedH = -1
    private var appliedFlags = 0
    private lateinit var menuParams: WindowManager.LayoutParams
    private var touchSlop = 12
    private var lastStartId = 0
    private var cachedPetRoot: String? = null

    private val longPress = Runnable {
        if (!moved && !rotating && alive) {
            longPressed = true
            clearPendingTap()
            if (menuShown) hideMenu() else showMenu()
        }
    }
    private var pendingTap: Runnable? = null

    private val ticker = object : Runnable {
        override fun run() {
            if (!alive || !visible) {
                ticking = false
                return
            }
            try {
                onTick()
            } catch (error: Throwable) {
                PetFloat.setError(this@PetFloatService, "动画中断：${error.message}")
            }
            if (alive && visible) {
                handler.postDelayed(this, FRAME_MS)
            } else {
                ticking = false
            }
        }
    }

    override fun onCreate() {
        super.onCreate()
        instance = this
        handler = Handler(Looper.getMainLooper())
        wm = applicationContext.getSystemService(WINDOW_SERVICE) as WindowManager
        touchSlop = ViewConfiguration.get(this).scaledTouchSlop
        val stored = getSharedPreferences(PetFloat.PREFS, MODE_PRIVATE)
        randomEnabled = stored.getBoolean("random_enabled", true)
        animating = stored.getBoolean("animating", true)
        nextRandomAt = SystemClock.elapsedRealtime() + RANDOM_MS
        buildParams()
        buildUi()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        try {
            ensureForeground()
        } catch (error: Throwable) {
            PetFloat.setError(this, "前台服务启动失败：${error.message}")
            stopSelf()
            return START_NOT_STICKY
        }
        lastStartId = startId
        val enabled = getSharedPreferences(PetFloat.PREFS, MODE_PRIVATE)
            .getBoolean("pet_enabled", false)
        when (intent?.action) {
            ACTION_HIDE -> hideWindow()
            ACTION_PLAY -> if (visible) playOnce(intent.getStringExtra("name") ?: "wave")
            else -> if (enabled || intent?.action == ACTION_SHOW) showWindow() else hideWindow()
        }
        return START_STICKY
    }

    override fun onDestroy() {
        alive = false
        savePosition()
        ticking = false
        handler.removeCallbacksAndMessages(null)
        removeMenuWindow()
        if (visible) {
            try {
                wm.removeView(root)
            } catch (_: Exception) {
            }
            visible = false
        }
        loader.shutdownNow()
        recycleAll()
        if (instance == this) instance = null
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null

    fun playOnce(name: String) {
        if (!alive || rotating || name.isBlank()) return
        once = name
        nextRandomAt = SystemClock.elapsedRealtime() + RANDOM_MS
        switchTo(name, resetIndex = true)
    }

    fun refreshLabels() {
        if (!::randomButton.isInitialized) return
        randomButton.text = if (randomEnabled) "随机：开" else "随机：关"
        pauseButton.text = if (animating) "暂停待机" else "继续待机"
    }

    private fun showWindow() {
        if (!visible) attachShell()
        if (frames.isNotEmpty() && !loading && once == null) {
            showCurrent()
            return
        }
        if (!loading) switchTo(loopName(), resetIndex = false)
    }

    private fun hideWindow() {
        if (menuShown) removeMenuWindow()
        savePosition()
        getSharedPreferences(PetFloat.PREFS, MODE_PRIVATE).edit()
            .putBoolean("pet_enabled", false).apply()
        ticking = false
        handler.removeCallbacks(ticker)
        if (visible) {
            try {
                wm.removeView(root)
            } catch (_: Exception) {
            }
            visible = false
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.N) {
            stopForeground(STOP_FOREGROUND_REMOVE)
        } else {
            @Suppress("DEPRECATION")
            stopForeground(true)
        }
        foreground = false
        stopSelf(lastStartId)
    }

    private fun ensureForeground() {
        if (foreground) return
        val notification = buildNotification()
        if (Build.VERSION.SDK_INT >= 29) {
            startForeground(NOTI_ID, notification, 1)
        } else {
            startForeground(NOTI_ID, notification)
        }
        foreground = true
    }

    private fun buildNotification(): Notification {
        val channelId = "zoro_pet"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val manager = getSystemService(NotificationManager::class.java)
            val channel = NotificationChannel(
                channelId, "索隆桌宠", NotificationManager.IMPORTANCE_DEFAULT
            )
            channel.setShowBadge(false)
            channel.description = "桌宠悬浮窗正在运行"
            manager.createNotificationChannel(channel)
        }
        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Notification.Builder(this, channelId)
        } else {
            @Suppress("DEPRECATION")
            Notification.Builder(this)
        }
        builder
            .setContentTitle("索隆桌宠")
            .setContentText("正在其他应用上层显示")
            .setSmallIcon(R.drawable.ic_pet_notify)
            .setOngoing(true)
        val launch = packageManager.getLaunchIntentForPackage(packageName)
        if (launch != null) {
            val pendingFlags = PendingIntent.FLAG_UPDATE_CURRENT or
                (if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) PendingIntent.FLAG_IMMUTABLE else 0)
            builder.setContentIntent(PendingIntent.getActivity(this, 1, launch, pendingFlags))
        }
        return builder.build()
    }

    private fun buildParams() {
        val type = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        } else {
            @Suppress("DEPRECATION")
            WindowManager.LayoutParams.TYPE_PHONE
        }
        val flags = WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
            WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL or
            WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN or
            WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS
        params = WindowManager.LayoutParams(
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            type,
            flags,
            PixelFormat.TRANSLUCENT
        )
        params.gravity = Gravity.TOP or Gravity.START
    }

    private fun buildUi() {
        root = LinearLayout(this)
        root.orientation = LinearLayout.HORIZONTAL
        root.gravity = Gravity.CENTER_VERTICAL
        root.setBackgroundColor(Color.TRANSPARENT)

        menuCard = LinearLayout(this)
        menuCard.orientation = LinearLayout.VERTICAL
        menuCard.setPadding(0, 0, 0, dp(8))
        menuCard.clipToOutline = false
        menuCard.elevation = 0f
        val cardBg = GradientDrawable()
        cardBg.setColor(Color.parseColor("#F6F3EA"))
        cardBg.cornerRadius = dp(18).toFloat()
        cardBg.setStroke(dp(1), Color.parseColor("#93C27C"))
        menuCard.background = cardBg

        val title = TextView(this)
        title.text = "索隆"
        title.gravity = Gravity.CENTER
        title.setTextColor(Color.parseColor("#10170F"))
        title.setBackgroundColor(Color.parseColor("#93C27C"))
        title.textSize = 15f
        title.setPadding(0, dp(10), 0, dp(10))
        menuCard.addView(
            title,
            LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            )
        )

        menuClip = FrameLayout(this)
        menuClip.clipChildren = true
        menuClip.clipToPadding = true
        menuClip.isClickable = true
        val clipLp = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, dp(200))
        clipLp.marginStart = dp(8)
        clipLp.marginEnd = dp(8)
        clipLp.topMargin = dp(8)
        menuCard.addView(menuClip, clipLp)

        menuScroll = ScrollView(this)
        menuScroll.isVerticalScrollBarEnabled = false
        menuScroll.isFillViewport = false
        menuScroll.overScrollMode = View.OVER_SCROLL_NEVER
        menuScroll.setOnTouchListener { _, event -> onMenuTouch(event) }
        menuClip.addView(
            menuScroll,
            FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT
            )
        )

        menu = LinearLayout(this)
        menu.orientation = LinearLayout.VERTICAL
        menuScroll.addView(
            menu,
            FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.WRAP_CONTENT
            )
        )

        menuThumb = View(this)
        val thumbBg = GradientDrawable()
        thumbBg.setColor(Color.parseColor("#93C27C"))
        thumbBg.cornerRadius = dp(3).toFloat()
        menuThumb.background = thumbBg
        menuThumb.visibility = View.INVISIBLE
        val thumbLp = FrameLayout.LayoutParams(dp(3), dp(36), Gravity.END or Gravity.TOP)
        thumbLp.marginEnd = dp(1)
        menuClip.addView(menuThumb, thumbLp)

        addButton("聊天") { openChat() }
        addButton("挥手") { playOnce("wave"); hideMenu() }
        addButton("点头") { playOnce("nod"); hideMenu() }
        addButton("坐下") { playOnce("sit"); hideMenu() }
        addButton("跑步") { playOnce("run"); hideMenu() }
        addButton("抱胸") { playOnce("smug"); hideMenu() }
        randomButton = addButton(if (randomEnabled) "随机：开" else "随机：关") {
            randomEnabled = !randomEnabled
            getSharedPreferences(PetFloat.PREFS, MODE_PRIVATE).edit()
                .putBoolean("random_enabled", randomEnabled).apply()
            if (randomEnabled) nextRandomAt = SystemClock.elapsedRealtime() + RANDOM_MS
            refreshLabels()
        }
        addButton("复位") { resetPosition(); hideMenu() }
        pauseButton = addButton(if (animating) "暂停待机" else "继续待机") {
            animating = !animating
            getSharedPreferences(PetFloat.PREFS, MODE_PRIVATE).edit()
                .putBoolean("animating", animating).apply()
            refreshLabels()
        }
        addButton("收起") { hideMenu(); hideWindow() }

        menuHint = TextView(this)
        menuHint.text = "上下滑动"
        menuHint.gravity = Gravity.CENTER
        menuHint.setTextColor(Color.parseColor("#5E6B62"))
        menuHint.textSize = 11f
        menuHint.setPadding(dp(8), dp(8), dp(8), dp(2))
        menuCard.addView(
            menuHint,
            LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            )
        )

        badge = TextView(this)
        badge.text = "索隆"
        badge.gravity = Gravity.CENTER
        badge.setTextColor(Color.parseColor("#10170F"))
        badge.setBackgroundColor(Color.parseColor("#93C27C"))
        badge.textSize = 16f
        badge.setOnTouchListener { _, event -> onPetTouch(event) }
        root.addView(badge, LinearLayout.LayoutParams(dp(132), dp(64)))

        image = ImageView(this)
        image.setBackgroundColor(Color.TRANSPARENT)
        image.scaleType = ImageView.ScaleType.FIT_XY
        image.contentDescription = "索隆"
        image.visibility = View.GONE
        image.setOnTouchListener { _, event -> onPetTouch(event) }
        root.addView(
            image,
            LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            )
        )
    }

    private fun addButton(label: String, click: () -> Unit): TextView {
        val view = TextView(this)
        view.text = label
        view.gravity = Gravity.CENTER
        view.setTextColor(Color.parseColor("#1C2B22"))
        view.textSize = 14f
        view.setPadding(dp(8), dp(11), dp(8), dp(11))
        view.background = buttonBackground(false)
        view.isClickable = false
        view.isFocusable = false
        view.tag = MenuAction(click)
        val lp = LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT,
            LinearLayout.LayoutParams.WRAP_CONTENT
        )
        lp.bottomMargin = dp(6)
        menu.addView(view, lp)
        return view
    }

    private fun buttonBackground(pressed: Boolean): GradientDrawable {
        val bg = GradientDrawable()
        bg.setColor(Color.parseColor(if (pressed) "#FF93C27C" else "#FFFFFFFF"))
        bg.cornerRadius = dp(12).toFloat()
        bg.setStroke(dp(1), Color.parseColor("#FFD5E4CC"))
        return bg
    }

    private fun setPressed(view: TextView?) {
        pressedItem?.let { old ->
            (old.background as? GradientDrawable)?.setColor(Color.parseColor("#FFFFFFFF"))
            old.setTextColor(Color.parseColor("#1C2B22"))
        }
        pressedItem = view
        view?.let { item ->
            (item.background as? GradientDrawable)?.setColor(Color.parseColor("#FF93C27C"))
            item.setTextColor(Color.parseColor("#10170F"))
        }
    }

    private fun onMenuTouch(event: MotionEvent): Boolean {
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                menuDownRawY = event.rawY
                menuLastRawY = event.rawY
                menuTouchMoved = false
                setPressed(buttonAt(event))
            }
            MotionEvent.ACTION_MOVE -> {
                val dy = event.rawY - menuLastRawY
                menuLastRawY = event.rawY
                if (!menuTouchMoved && kotlin.math.abs(event.rawY - menuDownRawY) > touchSlop) {
                    menuTouchMoved = true
                    setPressed(null)
                }
                if (menuTouchMoved) scrollMenuBy(dy)
            }
            MotionEvent.ACTION_UP -> {
                if (!menuTouchMoved) {
                    val hit = buttonAt(event)
                    setPressed(null)
                    val action = hit?.tag as? MenuAction
                    action?.run?.invoke()
                } else {
                    setPressed(null)
                }
            }
            MotionEvent.ACTION_CANCEL -> setPressed(null)
        }
        return true
    }

    private fun buttonAt(event: MotionEvent): TextView? {
        val y = event.y + menuScroll.scrollY
        val x = event.x
        for (i in 0 until menu.childCount) {
            val child = menu.getChildAt(i) as? TextView ?: continue
            if (x >= child.left && x <= child.right && y >= child.top && y <= child.bottom) {
                return child
            }
        }
        return null
    }

    private fun scrollMenuBy(dy: Float) {
        val maxScroll = (menuContentH - menuViewport).coerceAtLeast(0)
        if (maxScroll <= 0) return
        val next = (menuScroll.scrollY - dy).toInt().coerceIn(0, maxScroll)
        menuScroll.scrollTo(0, next)
        placeThumb(menuContentH, menuViewport)
    }

    private fun placeThumb(contentH: Int, viewport: Int) {
        val maxScroll = contentH - viewport
        if (maxScroll <= 0 || viewport <= 0) {
            menuThumb.visibility = View.INVISIBLE
            return
        }
        menuThumb.visibility = View.VISIBLE
        val thumbH = menuThumb.layoutParams.height
        val travel = (viewport - thumbH).coerceAtLeast(0)
        val fraction = menuScroll.scrollY.toFloat() / maxScroll.toFloat()
        menuThumb.translationY = travel * fraction.coerceIn(0f, 1f)
    }

    private fun layoutMenu() {
        val innerW = (dp(MENU_W) - dp(16)).coerceAtLeast(dp(80))
        menu.layoutParams = FrameLayout.LayoutParams(
            FrameLayout.LayoutParams.MATCH_PARENT,
            FrameLayout.LayoutParams.WRAP_CONTENT
        )
        menu.measure(
            View.MeasureSpec.makeMeasureSpec(innerW, View.MeasureSpec.EXACTLY),
            View.MeasureSpec.makeMeasureSpec(0, View.MeasureSpec.UNSPECIFIED)
        )
        menuContentH = menu.measuredHeight.coerceAtLeast(1)
        val (_, screenH) = screen()
        val maxViewport = minOf(dp(220), (screenH * 0.34f).toInt()).coerceAtLeast(dp(140))
        menuViewport = minOf(menuContentH, maxViewport)
        val clipLp = menuClip.layoutParams as LinearLayout.LayoutParams
        clipLp.width = LinearLayout.LayoutParams.MATCH_PARENT
        clipLp.height = menuViewport
        menuClip.layoutParams = clipLp
        val maxScroll = (menuContentH - menuViewport).coerceAtLeast(0)
        if (menuScroll.scrollY > maxScroll) menuScroll.scrollTo(0, maxScroll)
        menuHint.visibility = if (maxScroll > dp(2)) View.VISIBLE else View.GONE
        placeThumb(menuContentH, menuViewport)
    }

    private fun onPetTouch(event: MotionEvent): Boolean {
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                downX = event.rawX
                downY = event.rawY
                startX = params.x
                startY = params.y
                moved = false
                longPressed = false
                dragging = false
                handler.postDelayed(longPress, 480)
            }
            MotionEvent.ACTION_POINTER_DOWN -> {
                handler.removeCallbacks(longPress)
                clearPendingTap()
                beginRotate(event.rawX)
            }
            MotionEvent.ACTION_MOVE -> {
                if (event.pointerCount >= 2 || rotating) {
                    val dx = event.rawX - lastRotateX
                    lastRotateX = event.rawX
                    angle = (angle + dx * 0.5f) % 360f
                    if (angle < 0f) angle += 360f
                    showAngle()
                } else {
                    val dx = event.rawX - downX
                    val dy = event.rawY - downY
                    if (kotlin.math.abs(dx) + kotlin.math.abs(dy) > touchSlop) {
                        if (!moved && menuShown) {
                            hideMenu()
                            startX = params.x
                            startY = params.y
                            downX = event.rawX
                            downY = event.rawY
                        }
                        moved = true
                        dragging = true
                        handler.removeCallbacks(longPress)
                        params.x = startX + (event.rawX - downX).toInt()
                        params.y = startY + (event.rawY - downY).toInt()
                        clampPosition()
                        if (visible) wm.updateViewLayout(root, params)
                    }
                }
            }
            MotionEvent.ACTION_POINTER_UP -> {
                if (rotating && event.pointerCount <= 2) {
                    endRotate()
                    moved = true
                }
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                handler.removeCallbacks(longPress)
                dragging = false
                if (rotating) {
                    endRotate()
                } else if (!moved && !longPressed) {
                    if (menuShown) {
                        hideMenu()
                    } else {
                        registerTap()
                    }
                }
                if (moved) savePosition()
            }
        }
        return true
    }

    private fun registerTap() {
        val now = SystemClock.uptimeMillis()
        if (now - lastTap < 280) {
            clearPendingTap()
            lastTap = 0
            openChat()
            return
        }
        lastTap = now
        val token = now
        val job = Runnable {
            if (lastTap == token) hop()
        }
        pendingTap = job
        handler.postDelayed(job, 280)
    }

    private fun clearPendingTap() {
        pendingTap?.let { handler.removeCallbacks(it) }
        pendingTap = null
    }

    private fun beginRotate(x: Float) {
        if (rotating) return
        rotating = true
        once = null
        angle = 0f
        lastRotateX = x
        hideMenu()
        ensureTurntable()
    }

    private fun endRotate() {
        if (!rotating) return
        rotating = false
        switchTo(loopName(), resetIndex = false)
    }

    private fun ensureTurntable() {
        if (kept["turntable"] != null) {
            showAngle()
            return
        }
        if (turnLoading) return
        turnLoading = true
        loader.execute {
            val decoded = decodeFresh("turntable")
            handler.post {
                turnLoading = false
                if (!alive) {
                    decoded.forEach { recycle(it) }
                    return@post
                }
                kept["turntable"] = decoded
                if (rotating) showAngle()
            }
        }
    }

    private fun showAngle() {
        val list = kept["turntable"] ?: return
        if (list.isEmpty()) return
        var degrees = angle % 360f
        if (degrees < 0f) degrees += 360f
        val index = ((degrees / 10f).roundToInt() % list.size + list.size) % list.size
        image.setImageBitmap(list[index])
    }

    private fun hop() {
        if (once != null || rotating) return
        val height = image.height.takeIf { it > 0 } ?: image.layoutParams?.height ?: return
        image.animate().translationY(-height * 0.055f).setDuration(160).withEndAction {
            image.animate().translationY(0f).setDuration(200).start()
        }.start()
    }

    private fun openChat() {
        playOnce("wave")
        getSharedPreferences(PetFloat.PREFS, MODE_PRIVATE).edit()
            .putString("pending_page", "chat").commit()
        val launch = packageManager.getLaunchIntentForPackage(packageName) ?: return
        launch.addFlags(
            Intent.FLAG_ACTIVITY_NEW_TASK or
                Intent.FLAG_ACTIVITY_SINGLE_TOP or
                Intent.FLAG_ACTIVITY_CLEAR_TOP
        )
        startActivity(launch)
    }

    private fun showMenu() {
        if (menuShown) return
        menuShown = true
        refreshLabels()
        menuScroll.scrollTo(0, 0)
        layoutMenu()
        val cardW = dp(MENU_W)
        menuCard.measure(
            View.MeasureSpec.makeMeasureSpec(cardW, View.MeasureSpec.EXACTLY),
            View.MeasureSpec.makeMeasureSpec(0, View.MeasureSpec.UNSPECIFIED)
        )
        openMenuWindow(cardW, menuCard.measuredHeight.coerceAtLeast(dp(240)))
        menuCard.post {
            if (!menuShown || !menuAdded) return@post
            layoutMenu()
            menuCard.measure(
                View.MeasureSpec.makeMeasureSpec(cardW, View.MeasureSpec.EXACTLY),
                View.MeasureSpec.makeMeasureSpec(0, View.MeasureSpec.UNSPECIFIED)
            )
            val height = menuCard.measuredHeight.coerceAtLeast(dp(240))
            if (menuParams.height != height) {
                menuParams.height = height
                placeMenuWindow()
                try {
                    wm.updateViewLayout(menuCard, menuParams)
                } catch (_: Exception) {
                }
            }
        }
    }

    private fun hideMenu() {
        if (!menuShown && !menuAdded) return
        setPressed(null)
        menuScroll.scrollTo(0, 0)
        removeMenuWindow()
    }

    private fun openMenuWindow(width: Int, height: Int) {
        val type = if (::params.isInitialized) params.type else overlayType()
        if (!::menuParams.isInitialized) {
            menuParams = WindowManager.LayoutParams(
                width,
                height,
                type,
                WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL or
                    WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN or
                    WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
                PixelFormat.TRANSLUCENT
            )
            menuParams.gravity = Gravity.TOP or Gravity.START
        }
        menuParams.width = width
        menuParams.height = height
        placeMenuWindow()
        try {
            if (menuAdded) wm.updateViewLayout(menuCard, menuParams)
            else {
                wm.addView(menuCard, menuParams)
                menuAdded = true
            }
        } catch (error: Throwable) {
            menuAdded = false
            menuShown = false
            PetFloat.setError(this, "菜单打不开：${error.message}")
        }
    }

    private fun placeMenuWindow() {
        val (screenW, screenH) = screen()
        val petW = petSize().first
        var x = params.x - menuParams.width - dp(10)
        if (x < dp(4)) x = (params.x + petW + dp(10)).coerceAtMost(screenW - menuParams.width)
        var y = params.y
        if (y + menuParams.height > screenH - dp(8)) {
            y = (screenH - menuParams.height - dp(8)).coerceAtLeast(0)
        }
        menuParams.x = x.coerceAtLeast(0)
        menuParams.y = y.coerceAtLeast(0)
    }

    private fun removeMenuWindow() {
        menuShown = false
        if (!menuAdded) return
        menuAdded = false
        try {
            wm.removeView(menuCard)
        } catch (_: Exception) {
        }
    }

    private fun overlayType(): Int {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        } else {
            @Suppress("DEPRECATION")
            WindowManager.LayoutParams.TYPE_PHONE
        }
    }

    private fun petSize(): Pair<Int, Int> {
        if (frames.isNotEmpty() && image.visibility == View.VISIBLE) {
            val bmp = frames[frameIndex.coerceIn(frames.indices)]
            return bmp.width to bmp.height
        }
        return dp(132) to dp(64)
    }

    private fun applyWindowSize() {
        val (petW, petH) = petSize()
        params.width = petW
        params.height = petH
        commitWindow(force = false)
    }

    private fun commitWindow(force: Boolean) {
        if (!visible) return
        if (!force && params.width == appliedW && params.height == appliedH && params.flags == appliedFlags) return
        appliedW = params.width
        appliedH = params.height
        appliedFlags = params.flags
        try {
            wm.updateViewLayout(root, params)
        } catch (_: Exception) {
        }
    }

    private fun resetPosition() {
        val bmp = frames.firstOrNull() ?: kept["idle"]?.firstOrNull() ?: return
        val (screenW, screenH) = screen()
        val density = resources.displayMetrics.density
        params.x = screenW - bmp.width - (16 * density).toInt()
        params.y = screenH - bmp.height - (72 * density).toInt()
        clampPosition()
        if (visible) wm.updateViewLayout(root, params)
        savePosition()
    }

    private fun onTick() {
        if (rotating) {
            pushRandomIfBusy()
            return
        }
        if (loading) {
            pushRandomIfBusy()
            return
        }
        if (once != null) {
            if (frames.isEmpty()) return
            frameIndex++
            if (frameIndex >= frames.size) {
                once = null
                switchTo(loopName(), resetIndex = true)
            } else {
                showCurrent()
            }
            pushRandomIfBusy()
            return
        }
        val want = loopName()
        if (clip != want) {
            switchTo(want, resetIndex = true)
            pushRandomIfBusy()
            return
        }
        val busy = dragging || PetFloat.speechOn || !animating
        if (!busy && maybeStartRandom()) return
        if (animating && frames.isNotEmpty()) {
            frameIndex = (frameIndex + 1) % frames.size
            showCurrent()
        }
        if (busy) pushRandomIfBusy()
    }

    private fun maybeStartRandom(): Boolean {
        if (!randomEnabled) return false
        val now = SystemClock.elapsedRealtime()
        if (now < nextRandomAt) return false
        val choices = ACTIONS.filter { it != lastRandom }.ifEmpty { ACTIONS }
        val name = choices.random()
        lastRandom = name
        playOnce(name)
        return true
    }

    private fun pushRandomIfBusy() {
        if (!randomEnabled) return
        val now = SystemClock.elapsedRealtime()
        if (now >= nextRandomAt) nextRandomAt = now + RANDOM_MS
    }

    private fun loopName(): String = if (PetFloat.speechOn) "talk" else "idle"

    private fun switchTo(name: String, resetIndex: Boolean) {
        if (clip == name && frames.isNotEmpty() && !loading) {
            if (resetIndex) frameIndex = 0
            showCurrent()
            if (!visible) attachWindow()
            return
        }
        val cached = kept[name]
        if (cached != null && cached.isNotEmpty()) {
            replaceFrames(name, cached, resetIndex)
            loading = false
            if (!visible) attachWindow()
            return
        }
        loading = true
        val gen = ++genId
        loader.execute {
            val decoded = try {
                decodeFresh(name)
            } catch (_: Throwable) {
                emptyList()
            }
            handler.post {
                if (!alive || gen != genId) {
                    decoded.forEach { recycle(it) }
                    return@post
                }
                if (KEEP.contains(name)) kept[name] = decoded
                loading = false
                if (decoded.isEmpty()) {
                    once = null
                    val message = "没有动作帧：$name。${assetHint()}"
                    PetFloat.setError(this, message)
                    if (::badge.isInitialized) {
                        badge.text = "没找到图"
                        badge.visibility = View.VISIBLE
                    }
                    return@post
                }
                replaceFrames(name, decoded, resetIndex = true)
                PetFloat.setError(this, "")
                if (!visible) attachWindow()
            }
        }
    }

    private fun replaceFrames(name: String, next: List<Bitmap>, resetIndex: Boolean) {
        val previous = frames
        val previousClip = clip
        frames = next
        clip = name
        if (resetIndex) frameIndex = 0
        showCurrent()
        if (previousClip != name && !KEEP.contains(previousClip)) {
            previous.forEach { bmp ->
                if (!next.contains(bmp)) recycle(bmp)
            }
        }
    }

    private fun attachShell() {
        if (visible) return
        params.width = dp(132) + if (menuShown) dp(MENU_W + MENU_GAP) else 0
        params.height = dp(64)
        placeDefault(dp(132), dp(64))
        try {
            wm.addView(root, params)
            visible = true
            startTicker()
        } catch (error: Throwable) {
            visible = false
            PetFloat.setError(this, "悬浮窗创建失败：${error.javaClass.simpleName} ${error.message}")
        }
    }

    private fun attachWindow() {
        if (frames.isEmpty()) return
        if (!visible) attachShell()
        showCurrent()
    }

    private fun placeDefault(width: Int, height: Int) {
        val stored = getSharedPreferences(PetFloat.PREFS, MODE_PRIVATE)
        if (stored.getBoolean("has_pos", false)) {
            params.x = stored.getInt("pos_x", 0)
            params.y = stored.getInt("pos_y", 0)
        } else {
            val (screenW, screenH) = screen()
            val density = resources.displayMetrics.density
            params.x = screenW - width - (16 * density).toInt()
            params.y = screenH - height - (96 * density).toInt()
        }
        clampPosition()
    }

    private fun startTicker() {
        if (ticking) return
        ticking = true
        handler.postDelayed(ticker, FRAME_MS)
    }

    private fun showCurrent() {
        if (frames.isEmpty()) return
        if (frameIndex !in frames.indices) frameIndex = 0
        val bmp = frames[frameIndex]
        image.setImageBitmap(bmp)
        image.visibility = View.VISIBLE
        if (::badge.isInitialized) badge.visibility = View.GONE
        val lp = image.layoutParams
        if (lp == null || lp.width != bmp.width || lp.height != bmp.height) {
            image.layoutParams = LinearLayout.LayoutParams(bmp.width, bmp.height)
        }
        applyWindowSize()
    }

    private fun recycleAll() {
        val seen = HashSet<Bitmap>()
        for (list in kept.values) {
            for (bmp in list) {
                if (seen.add(bmp)) recycle(bmp)
            }
        }
        for (bmp in frames) {
            if (seen.add(bmp)) recycle(bmp)
        }
        kept.clear()
        frames = emptyList()
    }

    private fun decodeFresh(name: String): List<Bitmap> {
        val fromRoot = decodeFromSavedRoot(name)
        if (fromRoot.isNotEmpty()) return fromRoot
        val dir = resolveDir(name) ?: return emptyList()
        return decodeAssetDir(dir)
    }

    private fun decodeFromSavedRoot(name: String): List<Bitmap> {
        val root = getSharedPreferences(PetFloat.PREFS, MODE_PRIVATE)
            .getString("frames_root", "") ?: return emptyList()
        if (root.isBlank()) return emptyList()
        if (root.startsWith("asset:")) {
            val base = root.removePrefix("asset:").trim('/')
            return decodeAssetDir("$base/$name")
        }
        val dir = java.io.File(root, name)
        if (!dir.isDirectory) return emptyList()
        val files = dir.listFiles()
            ?.filter { it.isFile && (it.name.endsWith(".webp") || it.name.endsWith(".png")) }
            ?.sortedBy { it.name }
            ?: return emptyList()
        val out = ArrayList<Bitmap>(files.size)
        val opts = BitmapFactory.Options()
        opts.inScaled = false
        opts.inPreferredConfig = Bitmap.Config.ARGB_8888
        for (file in files) {
            val bmp = BitmapFactory.decodeFile(file.absolutePath, opts) ?: continue
            out.add(bmp)
        }
        return out
    }

    private fun decodeAssetDir(dir: String): List<Bitmap> {
        val names = try {
            assets.list(dir)
        } catch (_: Exception) {
            null
        }?.filter { it.endsWith(".webp") || it.endsWith(".png") }?.sorted() ?: return emptyList()
        val out = ArrayList<Bitmap>(names.size)
        for (file in names) {
            val bmp = decodeAsset("$dir/$file") ?: continue
            out.add(bmp)
        }
        return out
    }

    private fun resolveDir(name: String): String? {
        cachedPetRoot?.let { root ->
            val dir = if (root.isEmpty()) "pet/$name" else "$root/$name"
            if (decodeNames(dir).isNotEmpty()) return dir
        }
        val found = findPetRoot()
        if (found != null) cachedPetRoot = found
        if (found == null) return null
        val dir = if (found.isEmpty()) "pet/$name" else "$found/$name"
        return if (decodeNames(dir).isNotEmpty()) dir else null
    }

    private fun decodeNames(dir: String): List<String> {
        return try {
            assets.list(dir)?.filter { it.endsWith(".webp") || it.endsWith(".png") } ?: emptyList()
        } catch (_: Exception) {
            emptyList()
        }
    }

    private fun findPetRoot(): String? {
        fun walk(prefix: String, depth: Int): String? {
            if (depth < 0) return null
            val children = try {
                assets.list(prefix)
            } catch (_: Exception) {
                null
            } ?: return null
            val leaf = prefix.substringAfterLast('/', prefix)
            if ((leaf == "idle") && children.any { it == "f_000.webp" || it == "f_000.png" }) {
                val parent = prefix.substringBeforeLast('/', "")
                return parent
            }
            for (child in children) {
                if (child.contains('.')) continue
                val next = if (prefix.isEmpty()) child else "$prefix/$child"
                walk(next, depth - 1)?.let { return it }
            }
            return null
        }
        return walk("", 8)
    }

    private fun decodeAsset(path: String): Bitmap? {
        return try {
            assets.open(path).use { input ->
                val bytes = input.readBytes()
                val opts = BitmapFactory.Options()
                opts.inScaled = false
                opts.inPreferredConfig = Bitmap.Config.ARGB_8888
                BitmapFactory.decodeByteArray(bytes, 0, bytes.size, opts)
            }
        } catch (_: Throwable) {
            null
        }
    }

    private fun assetHint(): String {
        val top = assets.list("")?.take(24)?.joinToString(",") ?: ""
        val pet = assets.list("pet")?.joinToString(",") ?: ""
        return "assets=[$top] pet=[$pet]"
    }

    private fun screen(): Pair<Int, Int> {
        val metrics = resources.displayMetrics
        return metrics.widthPixels to metrics.heightPixels
    }

    private fun clampPosition() {
        val (screenW, screenH) = screen()
        val width = image.width.takeIf { it > 0 } ?: frames.firstOrNull()?.width ?: dp(140)
        val height = image.height.takeIf { it > 0 } ?: frames.firstOrNull()?.height ?: dp(180)
        params.x = params.x.coerceIn(-width / 3, screenW - width * 2 / 3)
        params.y = params.y.coerceIn(-height / 6, screenH - height / 3)
    }

    private fun savePosition() {
        if (!::params.isInitialized || !visible) return
        getSharedPreferences(PetFloat.PREFS, MODE_PRIVATE).edit()
            .putBoolean("has_pos", true)
            .putInt("pos_x", params.x)
            .putInt("pos_y", params.y)
            .apply()
    }

    private fun recycle(bitmap: Bitmap) {
        if (!bitmap.isRecycled) bitmap.recycle()
    }

    private fun dp(value: Int): Int {
        return (value * resources.displayMetrics.density + 0.5f).toInt()
    }

    companion object {
        const val ACTION_SHOW = "zoro.pet.SHOW"
        const val ACTION_HIDE = "zoro.pet.HIDE"
        const val ACTION_PLAY = "zoro.pet.PLAY"
        const val NOTI_ID = 42
        const val FRAME_MS = 83L
        const val MENU_W = 132
        const val MENU_GAP = 8
        const val RANDOM_MS = 10_000L
        val ACTIONS = listOf("wave", "nod", "sit", "run", "smug")
        val KEEP = setOf("idle", "talk", "turntable")

        @Volatile
        var instance: PetFloatService? = null
    }
}

private class MenuAction(val run: () -> Unit)
