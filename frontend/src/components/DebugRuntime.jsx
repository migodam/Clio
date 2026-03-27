import { useEffect } from 'react'
import { invoke } from '@tauri-apps/api/core'
import { mergeDebugLogs, pushDebugLog } from '../debugLog'

export default function DebugRuntime() {
  useEffect(() => {
    let debugLogReadFailed = false

    pushDebugLog({
      source: 'frontend',
      message: `App mounted at ${window.location.pathname}`,
    })

    const handleError = (event) => {
      pushDebugLog({
        level: 'error',
        source: 'window.onerror',
        message: event.message || 'Unknown frontend error',
      })
    }

    const handleRejection = (event) => {
      pushDebugLog({
        level: 'error',
        source: 'unhandledrejection',
        message: String(event.reason || 'Unhandled promise rejection'),
      })
    }

    window.addEventListener('error', handleError)
    window.addEventListener('unhandledrejection', handleRejection)

    const syncLogs = () => {
      invoke('get_debug_logs')
        .then((logs) => {
          debugLogReadFailed = false
          mergeDebugLogs(logs)
        })
        .catch((error) => {
          if (!debugLogReadFailed) {
            debugLogReadFailed = true
            pushDebugLog({
              level: 'warn',
              source: 'frontend',
              message: `Failed to read Tauri debug logs: ${String(error)}`,
            })
          }
        })
    }

    syncLogs()
    const intervalId = window.setInterval(syncLogs, 1000)

    return () => {
      window.removeEventListener('error', handleError)
      window.removeEventListener('unhandledrejection', handleRejection)
      window.clearInterval(intervalId)
    }
  }, [])

  return null
}
