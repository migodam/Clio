// Phase 3 TODO: implement drag-drop → POST /pin_file

function DropZone({ children }) {
  const handleDragOver = (e) => {
    e.preventDefault()
    console.log('[DropZone] drag over', e.dataTransfer.types)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    const files = Array.from(e.dataTransfer.files)
    console.log('[DropZone] dropped files:', files.map(f => f.name))
    // TODO Phase 3: POST each file path to /pin_file
  }

  return (
    <div onDragOver={handleDragOver} onDrop={handleDrop}>
      {children}
    </div>
  )
}

export default DropZone
