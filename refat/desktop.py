# desktop.py - desktop version: shows the same pages as the website in its own window.
import webview

from app import app

webview.create_window('Travel Agency', app, width=1100, height=780, min_size=(800, 600))
webview.start()
