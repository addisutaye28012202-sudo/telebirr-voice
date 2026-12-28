[app]
title = Telebirr Taxi Voice
package.name = telebirrvoice
package.domain = org.taxi
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 1.0
requirements = python3,kivy,plyer,pyjnius,android
orientation = portrait
fullscreen = 0
android.permissions = READ_SMS,RECEIVE_SMS,INTERNET,WAKE_LOCK
android.api = 33
android.minapi = 21
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
