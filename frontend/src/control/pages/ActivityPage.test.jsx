import { render, screen, waitFor } from '@testing-library/react'
import ActivityPage from './ActivityPage'

describe('ActivityPage', () => {
  it('renders event raw_content from range APIs', async () => {
    global.fetch = vi.fn(async () => ({
      ok: true,
      json: async () => ({
        by_type: { file: 1 },
        total_events: 1,
        events: [
          { id: '1', timestamp: 10, app_name: 'Code.exe', raw_content: 'edited README' },
        ],
      }),
    }))

    render(<ActivityPage />)

    await waitFor(() => {
      expect(screen.getByText(/edited README/)).toBeInTheDocument()
    })
  })
})
