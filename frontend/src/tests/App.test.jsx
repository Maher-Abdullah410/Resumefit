import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { ScoreGauge } from '../components/ui/ScoreGauge.jsx'
import { AuthProvider } from '../context/AuthContext.jsx'
import { ThemeProvider } from '../context/ThemeContext.jsx'
import Home from '../pages/Home.jsx'
import { api } from '../services/api.js'

describe('ResumeFit Frontend UI', () => {
  it('renders ScoreGauge with Strong label for scores >= 80', () => {
    render(<ScoreGauge score={88} />)
    expect(screen.getByText('88')).toBeInTheDocument()
    expect(screen.getByText('Strong')).toBeInTheDocument()
  })

  it('renders ScoreGauge with Weak label for scores < 50', () => {
    render(<ScoreGauge score={42} />)
    expect(screen.getByText('42')).toBeInTheDocument()
    expect(screen.getByText('Weak')).toBeInTheDocument()
  })

  it('renders Landing Page with ResumeFit brand, features, and ATS estimate notice', async () => {
    vi.spyOn(api, 'refresh').mockRejectedValue(new Error('not signed in'))
    render(
      <MemoryRouter>
        <ThemeProvider>
          <AuthProvider>
            <Home />
          </AuthProvider>
        </ThemeProvider>
      </MemoryRouter>
    )
    expect(await screen.findByText(/Pass the ATS check/i)).toBeInTheDocument()
    expect(screen.getByText(/Beginner Resume Builder/i)).toBeInTheDocument()
    expect(screen.getAllByText(/ATS scores are estimates/i).length).toBeGreaterThan(0)
  })
})
