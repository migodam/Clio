import { useState, useEffect, useRef } from 'react'
import { usePetState } from '../context/PetStateContext'
import { API_BASE } from '../constants'

function DropZone({ children }) {
  const { requestState, resetSleepTimer } = usePetState()
  const [isDragOver, setIsDragOver] = useState(false)
  const [toast, setToast] = useState(null)
  const toastTimerRef = useRef(null)

  const showToast = (msg) => {
    setToast(msg)
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current)
    toastTimerRef.current = setTimeout(() => setToast(null), 3000)
  }

  useEffect(() => {
    return () => { if (toastTimerRef.current) clearTimeout(toastTimerRef.current) }
  }, [])

  const handleDragOver = (e) => {
    e.preventDefault()
    e.stopPropagation()
    if (!isDragOver) {
      setIsDragOver(true)
      requestState('receive_file')
    }
  }

  const handleDragLeave = (e) => {
    // Only trigger if leaving the DropZone entirely (not entering a child)
    if (e.currentTarget.contains(e.relatedTarget)) return
    setIsDragOver(false)
    requestState('idle')
  }

  const handleDrop = async (e) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragOver(false)
    resetSleepTimer()

    const files = Array.from(e.dataTransfer.files)
    if (!files.length) return

    let successCount = 0
    let failCount = 0

    for (const file of files) {
      try {
        let resp
        if (file.path) {
          resp = await fetch(`${API_BASE}/pin_file`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ file_path: file.path }),
          })
        } else {
          const formData = new FormData()
          formData.append('file', file)
          resp = await fetch(`${API_BASE}/pin_file`, {
            method: 'POST',
            body: formData,
          })
        }
        if (resp.ok) {
          successCount++
        } else {
          failCount++
        }
      } catch {
        failCount++
      }
    }

    if (successCount > 0 && failCount === 0) {
      requestState('happy')
      const name = files.length === 1 ? files[0].name : `${files.length} files`
      showToast(`Got it! I'll remember ${name} 📎`)
    } else if (successCount > 0) {
      requestState('happy')
      showToast(`Got it! Pinned ${successCount}, failed ${failCount}`)
    } else {
      requestState('confused')
      showToast("I couldn't read that file 😕")
    }

    // Reset pet state after animation completes (happy=6 frames at 10fps = ~600ms, confused=6 at 6fps = ~1000ms)
    setTimeout(() => requestState('idle'), 1200)
  }

  return (
    <div
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      style={{
        position: 'relative',
        width: '100%',
        height: '100%',
      }}
    >
      {/* Drag overlay */}
      {isDragOver && (
        <div style={{
          position: 'absolute', inset: 0,
          border: '2px dashed #9b59b6',
          borderRadius: 8,
          background: 'rgba(155, 89, 182, 0.15)',
          zIndex: 10,
          pointerEvents: 'none',
        }} />
      )}

      {/* Toast notification */}
      {toast && (
        <div style={{
          position: 'absolute',
          bottom: 8, left: '50%',
          transform: 'translateX(-50%)',
          background: 'rgba(0,0,0,0.75)',
          color: '#fff',
          padding: '4px 10px',
          borderRadius: 6,
          fontSize: 11,
          whiteSpace: 'nowrap',
          zIndex: 20,
        }}>
          {toast}
        </div>
      )}

      {children}
    </div>
  )
}

export default DropZone
