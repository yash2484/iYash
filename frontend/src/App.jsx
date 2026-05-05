import { BrowserRouter, Routes, Route } from 'react-router-dom'

/**
 * Root router. All routes are defined here.
 * Phases 5 & 6 fill in the actual page components.
 */
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<div className="p-8 text-brand-dark">iYash — coming soon</div>} />
      </Routes>
    </BrowserRouter>
  )
}
