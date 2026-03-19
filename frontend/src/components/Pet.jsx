// Phase 3 TODO: replace with PNG sprite sheet player
// 7 animation states: idle, thinking, talking, happy, receive_file, drag, sleep

function Pet() {
  return (
    <div style={{
      width: 120,
      height: 120,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      fontSize: '48px',
      userSelect: 'none',
    }}>
      🐾 sprite goes here
    </div>
  )
}

export default Pet
