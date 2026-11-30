import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent, type RefObject } from 'react'

type Side = 'left' | 'right'
type Panel = { open: boolean; width: number }
const defaults = { left: { open: true, width: 224 }, right: { open: true, width: 336 } }
const minimum = { left: 180, right: 260 }
const storageKey = 'pconfig.workspace.panels'

function restore() {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey) ?? '{}')
    return {
      left: validate('left', saved?.left),
      right: validate('right', saved?.right),
    }
  } catch {
    return defaults
  }
}

function validate(side: Side, panel?: Partial<Panel>): Panel {
  return {
    open: typeof panel?.open === 'boolean' ? panel.open : true,
    width: typeof panel?.width === 'number' && Number.isFinite(panel.width)
      ? Math.min(640, Math.max(minimum[side], panel.width))
      : defaults[side].width,
  }
}

export function useWorkspacePanels(workspace: RefObject<HTMLElement | null>) {
  const [panels, setPanels] = useState(restore)
  const [width, setWidth] = useState(window.innerWidth)
  const drag = useRef<{ side: Side; x: number; width: number } | null>(null)

  useEffect(() => {
    const element = workspace.current
    if (!element) return
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width))
    observer.observe(element)
    return () => observer.disconnect()
  }, [workspace])

  useEffect(() => {
    try { localStorage.setItem(storageKey, JSON.stringify(panels)) } catch { /* Storage may be disabled. */ }
  }, [panels])

  const available = width - 420 - 6 * (Number(panels.left.open) + Number(panels.right.open))
  const leftMin = panels.left.open ? minimum.left : 0
  const rightMin = panels.right.open ? minimum.right : 0
  const left = panels.left.open ? Math.max(leftMin, Math.min(panels.left.width, available - rightMin)) : 0
  const right = panels.right.open ? Math.max(rightMin, Math.min(panels.right.width, available - left)) : 0
  const widths = { left, right }

  function resize(side: Side, next: number) {
    const other = side === 'left' ? 'right' : 'left'
    const max = Math.min(640, available - widths[other])
    setPanels((current) => ({
      ...current,
      [side]: { ...current[side], width: Math.max(minimum[side], Math.min(max, next)) },
    }))
  }

  function separator(side: Side) {
    const direction = side === 'left' ? 1 : -1
    return {
      role: 'separator',
      tabIndex: 0,
      'aria-orientation': 'vertical' as const,
      'aria-label': side === 'left' ? 'Ширина списку збірок' : 'Ширина чату',
      'aria-valuemin': minimum[side],
      'aria-valuemax': Math.max(minimum[side], Math.min(640, available - widths[side === 'left' ? 'right' : 'left'])),
      'aria-valuenow': Math.round(widths[side]),
      onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
        if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return
        event.preventDefault()
        resize(side, widths[side] + 16 * direction * (event.key === 'ArrowRight' ? 1 : -1))
      },
      onPointerDown(event: PointerEvent<HTMLDivElement>) {
        if (!event.isPrimary || event.button !== 0) return
        drag.current = { side, x: event.clientX, width: widths[side] }
        event.currentTarget.setPointerCapture(event.pointerId)
      },
      onPointerMove(event: PointerEvent<HTMLDivElement>) {
        const start = drag.current
        if (event.isPrimary && start?.side === side) resize(side, start.width + direction * (event.clientX - start.x))
      },
      onLostPointerCapture() { drag.current = null },
    }
  }

  return {
    panels, widths, separator,
    toggle(side: Side) {
      setPanels((current) => ({ ...current, [side]: { ...current[side], open: !current[side].open } }))
    },
  }
}
