import { useLayoutEffect, useRef, type ComponentPropsWithoutRef } from 'react'

type Props = Omit<ComponentPropsWithoutRef<'textarea'>, 'rows' | 'value'> & { value: string }

export function AutoGrowingTextarea({ className, value, ...props }: Props) {
  const ref = useRef<HTMLTextAreaElement>(null)

  useLayoutEffect(() => {
    const field = ref.current
    if (!field || CSS.supports('field-sizing', 'content')) return

    function fit(textarea: HTMLTextAreaElement) {
      textarea.style.height = 'auto'
      const border = textarea.offsetHeight - textarea.clientHeight
      textarea.style.height = `${textarea.scrollHeight + border}px`
    }

    fit(field)
    let width = field.clientWidth
    const observer = new ResizeObserver(() => {
      const nextWidth = field.clientWidth
      if (nextWidth === width) return
      width = nextWidth
      fit(field)
    })
    observer.observe(field)
    return () => observer.disconnect()
  }, [value])

  return <textarea {...props} ref={ref} rows={1} className={`auto-growing-textarea ${className ?? ''}`} value={value} />
}
