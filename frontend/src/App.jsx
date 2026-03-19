import Pet from './components/Pet'
import ChatBubble from './components/ChatBubble'

function App() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', height: '100vh' }}>
      <Pet />
      <ChatBubble />
    </div>
  )
}

export default App
