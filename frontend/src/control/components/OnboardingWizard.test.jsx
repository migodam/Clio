import { MemoryRouter } from 'react-router-dom'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { vi } from 'vitest'
import OnboardingWizard from './OnboardingWizard'

vi.mock('@tauri-apps/api/core', () => ({
  invoke: vi.fn(async () => null),
}))

const navigateMock = vi.fn()

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom')
  return {
    ...actual,
    useNavigate: () => navigateMock,
  }
})

function mockFetchSequence(sequence) {
  global.fetch = vi.fn(async (url, options) => {
    const next = sequence.shift()
    if (!next) {
      throw new Error(`Unexpected fetch: ${url}`)
    }
    if (typeof next === 'function') return next(url, options)
    return {
      ok: next.ok ?? true,
      json: async () => next.body,
    }
  })
}

describe('OnboardingWizard', () => {
  beforeEach(() => {
    navigateMock.mockReset()
    localStorage.clear()
  })

  it('renders local mode onboarding flow', async () => {
    mockFetchSequence([
      { body: { LLM_MODE: 'local', LLM_MODEL: 'llama3.1:8b', WATCH_DIRS: '' } },
      { body: { models: ['llama3.1:8b'] } },
      { body: { capabilities: { ollama_available: true, screenpipe_available: false }, backend_port: 8765 } },
    ])

    render(
      <MemoryRouter>
        <OnboardingWizard />
      </MemoryRouter>,
    )

    await screen.findByText('Choose your runtime')
    fireEvent.click(screen.getByText('Continue'))
    expect(await screen.findByText('Dependency check')).toBeInTheDocument()
    fireEvent.click(screen.getByText('Continue'))
    expect(await screen.findByText('Model selection')).toBeInTheDocument()
    expect(screen.getAllByDisplayValue('llama3.1:8b').length).toBeGreaterThan(0)
  })

  it('supports switching to API mode in onboarding', async () => {
    mockFetchSequence([
      { body: { LLM_MODE: 'local', LLM_MODEL: 'qwen3:8b', WATCH_DIRS: '' } },
      { body: { models: [] } },
      { body: { capabilities: { ollama_available: false, screenpipe_available: false }, backend_port: 8765 } },
    ])

    render(
      <MemoryRouter>
        <OnboardingWizard />
      </MemoryRouter>,
    )

    await screen.findByText('Choose your runtime')
    fireEvent.click(screen.getAllByRole('radio')[1])
    fireEvent.click(screen.getByText('Continue'))

    expect(await screen.findByText('Dependency check')).toBeInTheDocument()
    fireEvent.change(screen.getByPlaceholderText('https://api.openai.com/v1'), {
      target: { value: 'https://example.com/v1' },
    })
    fireEvent.change(screen.getByPlaceholderText('Enter API key'), {
      target: { value: 'sk-test' },
    })

    await waitFor(() => {
      expect(screen.getByText('Continue')).not.toBeDisabled()
    })
  })
})
