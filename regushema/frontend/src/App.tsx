import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { TopBar } from './components/layout/TopBar'
import { Dashboard } from './pages/Dashboard'
import { WorkspacePage } from './pages/WorkspacePage'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 2,
    },
  },
})

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div className="flex flex-col h-screen bg-surface text-white overflow-hidden">
          <TopBar />
          <main className="flex-1 flex overflow-hidden">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/workspace" element={<WorkspacePage />} />
              <Route path="/workspace/:documentId" element={<WorkspacePage />} />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
