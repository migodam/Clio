"""
Application state — module-level references set during lifespan startup.

Read by status endpoint and other components that need collector references.
"""

file_watcher = None
window_tracker = None
screen_pipe = None
