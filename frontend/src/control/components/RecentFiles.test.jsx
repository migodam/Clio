import { render, screen, waitFor } from '@testing-library/react'
import RecentFiles from './RecentFiles'

describe('RecentFiles', () => {
  it('renders file_name from the API response', async () => {
    global.fetch = vi.fn(async () => ({
      ok: true,
      json: async () => ({
        files: [
          { id: '1', file_name: 'notes.md', file_type: '.md', modified_at: 10 },
        ],
      }),
    }))

    render(<RecentFiles />)

    await waitFor(() => {
      expect(screen.getByText('notes.md')).toBeInTheDocument()
    })
  })
})
