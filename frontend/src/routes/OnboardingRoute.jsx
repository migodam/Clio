import OnboardingWizard from '../control/components/OnboardingWizard'

export default function OnboardingRoute() {
  return (
    <div style={{ minHeight: '100vh', background: '#f5f6fa', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <OnboardingWizard />
    </div>
  )
}
