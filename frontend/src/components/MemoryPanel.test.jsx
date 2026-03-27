import { render, screen, waitFor } from '@testing-library/react'
import MemoryPanel from './MemoryPanel'

describe('MemoryPanel', () => {
  it('consumes the items wrapper from /memory/pinned', async () => {
    global.fetch = vi.fn(async (url) => {
      if (String(url).includes('/memory/pinned')) {
        return { ok: true, json: async () => ({ items: [{ id: '1', source_type: 'text', display_name: 'Pinned note', created_at: 1 }] }) }
      }
      if (String(url).includes('/events/today')) {
        return {
          ok: true,
          json: async () => ({
            top_apps: [{ app_name: 'Code.exe', count: 2 }],
            events: [{ id: 'e1', timestamp: 10, app_name: 'Code.exe', raw_content: 'editing files' }],
          }),
        }
      }
      return {
        ok: true,
        json: async () => ({
          events_total: 5,
          queue: { buffered: 0, avg_flush_time_ms: 10 },
          collectors: { file_watcher: 'running', window_tracker: 'running', screenpipe: 'disabled' },
        }),
      }
    })

    render(<MemoryPanel show onClose={() => {}} />)

    await waitFor(() => {
      expect(screen.getByText(/Pinned note/)).toBeInTheDocument()
    })
    expect(screen.getAllByText(/Code\.exe/).length).toBeGreaterThan(0)
  })
})
