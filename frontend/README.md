# Clio Frontend (Phase 3)

Tauri 2.x + React 18 desktop app. Not yet implemented.

## Setup (when ready)
```bash
npm create tauri-app@latest . -- --template react
npm install
npm run tauri dev
```

## Architecture
- `src/components/Pet.jsx` — PNG sprite player (7 animation states)
- `src/components/ChatBubble.jsx` — SSE stream consumer for /chat
- `src/components/DropZone.jsx` — file drag-drop → POST /pin_file
- `src/components/MemoryPanel.jsx` — view/delete pinned memories
- `src-tauri/tauri.conf.json` — transparent, borderless, always-on-top window config

## Window config (tauri.conf.json excerpt)
```json
{
  "windows": [{
    "transparent": true,
    "decorations": false,
    "alwaysOnTop": true,
    "width": 200,
    "height": 400
  }]
}
```
