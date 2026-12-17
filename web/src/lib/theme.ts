export interface ThemeColors { ink: string; muted: string; line: string; surface: string }

/** Resolve theme colors to concrete values. Canvas libraries cannot read oklch variables. */
export function themeColors(): ThemeColors {
  const probe = document.createElement('span')
  probe.style.display = 'none'
  document.body.appendChild(probe)
  const pixel = document.createElement('canvas')
  pixel.width = pixel.height = 1
  const context = pixel.getContext('2d', { willReadFrequently: true })
  const resolve = (cssVar: string): string => {
    probe.style.color = `var(${cssVar})`
    const computed = getComputedStyle(probe).color
    if (!context) {
      return computed
    }
    // Drawing one pixel converts any CSS color syntax to plain RGBA.
    context.clearRect(0, 0, 1, 1)
    context.fillStyle = computed
    context.fillRect(0, 0, 1, 1)
    const [r, g, b, a] = context.getImageData(0, 0, 1, 1).data
    return `rgba(${r}, ${g}, ${b}, ${(a / 255).toFixed(3)})`
  }
  const colors = {
    ink: resolve('--foreground'),
    muted: resolve('--muted-foreground'),
    line: resolve('--border'),
    surface: resolve('--card'),
  }
  probe.remove()
  return colors
}
