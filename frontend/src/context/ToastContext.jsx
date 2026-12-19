import { createContext, useCallback, useContext, useState } from 'react'

const Ctx = createContext(() => {})
export const useToast = () => useContext(Ctx)

export function ToastProvider({ children }) {
  const [items, setItems] = useState([])
  const toast = useCallback((message, kind = 'ok') => {
    const id = Math.random()
    setItems((x) => [...x, { id, message, kind }])
    setTimeout(() => setItems((x) => x.filter((i) => i.id !== id)), 4500)
  }, [])
  return (
    <Ctx.Provider value={toast}>
      {children}
      <div className="fixed bottom-4 left-1/2 z-[60] flex w-[92vw] max-w-sm -translate-x-1/2 flex-col gap-2" role="status" aria-live="polite">
        {items.map((i) => (
          <div key={i.id} className={`rounded-xl border px-4 py-3 text-sm shadow-lg backdrop-blur ${i.kind === 'err' ? 'border-rose-400/50 bg-rose-950/90 text-rose-100' : 'border-cyan-400/40 bg-night-800/95 text-cyan-50'}`}>
            {i.message}
          </div>
        ))}
      </div>
    </Ctx.Provider>
  )
}
