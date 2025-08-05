import { useEffect } from 'react'
import Lenis from 'lenis'

interface LenisOptions {
  duration?: number
  easing?: (t: number) => number
  direction?: 'vertical' | 'horizontal'
  gestureDirection?: 'vertical' | 'horizontal' | 'both'
  smooth?: boolean
  mouseMultiplier?: number
  smoothTouch?: boolean
  touchMultiplier?: number
  infinite?: boolean
  wrapper?: HTMLElement
  content?: HTMLElement
}

export function useLenis(options: LenisOptions = {}) {
  useEffect(() => {
    const lenis = new Lenis({
      duration: 1.2,
      easing: (t: number) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
      direction: 'vertical',
      gestureDirection: 'vertical',
      smooth: true,
      mouseMultiplier: 1,
      smoothTouch: false,
      touchMultiplier: 2,
      infinite: false,
      ...options
    })

    function raf(time: number) {
      lenis.raf(time)
      requestAnimationFrame(raf)
    }

    requestAnimationFrame(raf)

    // Add to window for debugging
    if (typeof window !== 'undefined') {
      ;(window as any).lenis = lenis
    }

    return () => {
      lenis.destroy()
      if (typeof window !== 'undefined') {
        delete (window as any).lenis
      }
    }
  }, [])
}

// Hook for programmatic scrolling
export function useLenisScroll() {
  const scrollTo = (target: string | number | HTMLElement, options?: {
    offset?: number
    duration?: number
    easing?: (t: number) => number
    immediate?: boolean
    lock?: boolean
    onComplete?: () => void
  }) => {
    const lenis = (window as any).lenis as Lenis
    if (lenis) {
      lenis.scrollTo(target, options)
    }
  }

  const scrollToTop = (options?: Parameters<typeof scrollTo>[1]) => {
    scrollTo(0, options)
  }

  const scrollToElement = (selector: string, options?: Parameters<typeof scrollTo>[1]) => {
    const element = document.querySelector(selector)
    if (element) {
      scrollTo(element as HTMLElement, options)
    }
  }

  const stop = () => {
    const lenis = (window as any).lenis as Lenis
    if (lenis) {
      lenis.stop()
    }
  }

  const start = () => {
    const lenis = (window as any).lenis as Lenis
    if (lenis) {
      lenis.start()
    }
  }

  return {
    scrollTo,
    scrollToTop,
    scrollToElement,
    stop,
    start
  }
}