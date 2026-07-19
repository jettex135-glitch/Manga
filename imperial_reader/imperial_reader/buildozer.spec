[app]
title = Imperial Reader
package.name = imperialreader
package.domain = org.imperial
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,txt,ttf
version = 1.0.0
requirements = python3,kivy==2.2.1,requests,beautifulsoup4,Pillow,urllib3
orientation = portrait
fullscreen = 0
android.api = 33
android.minapi = 21
android.archs = arm64-v8a
android.accept_sdk_license = true
android.permissions = INTERNET,ACCESS_NETWORK_STATE,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.wakelock = True
android.presplash_color = #0a0a0f
android.theme = @android:style/Theme.NoTitleBar
[buildozer]
log_level = 2
warn_on_root = 0
