/**
 * Design tokens: the single source of colours, type, spacing, radii and shadows. `applyTheme()`
 * writes them as CSS custom properties on the document root (`--color-…`, `--space-…`,
 * `--text-…`, `--radius-…`, `--shadow-…`); `index.css` uses only these variables.
 *
 * Contrast: every text/background pair below meets WCAG 2.1 AA (≥ 4.5:1 for text, ≥ 3:1 for
 * input borders and focus rings). Change colours in pairs and re-run the Playwright axe check.
 * Outcome colours never carry meaning alone: every outcome also has a text label and an icon.
 */
export const theme = {
  color: {
    // Neutrals (slate)
    text: '#0f172a',
    textMuted: '#475569',
    background: '#f4f7f9',
    surface: '#ffffff',
    surfaceSunken: '#eef2f6',
    border: '#d6dee7',
    borderStrong: '#7b8899',
    // Brand: deep teal primary, indigo accent
    primary: '#0f766e',
    primaryHover: '#115e59',
    primarySoft: '#e3f3f1',
    primaryText: '#ffffff',
    accent: '#4338ca',
    accentSoft: '#eef0ff',
    focus: '#4338ca',
    // Demo banner: slim and calm
    bannerBackground: '#fdf6e3',
    bannerText: '#5f4500',
    bannerBorder: '#ecd9a4',
    // Data-source markers (kept visually distinct from medical outcomes)
    sampleBackground: '#f1f5f9',
    sampleText: '#334155',
    sampleBorder: '#7b8899',
    reportBackground: '#e8f6ee',
    reportText: '#14532d',
    reportBorder: '#9fd5b6',
    // Calm notice (disclaimer)
    noticeBackground: '#eef6f7',
    noticeText: '#123f3c',
    noticeBorder: '#0f766e',
    errorText: '#b42318',
    errorBackground: '#fef3f2',
    // Outcomes
    suspectedBackground: '#fff1f2',
    suspectedText: '#9f1239',
    suspectedBorder: '#f6b8c3',
    suspectedSolid: '#be123c',
    inconclusiveBackground: '#fef9e7',
    inconclusiveText: '#7c4a03',
    inconclusiveBorder: '#f3d27a',
    inconclusiveSolid: '#c27c0e',
    nonOsccBackground: '#effaf3',
    nonOsccText: '#166534',
    nonOsccBorder: '#a6dcb8',
    nonOsccSolid: '#15803d',
  },
  font: {
    sans: "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif",
    mono: "ui-monospace, 'Cascadia Mono', 'Segoe UI Mono', Consolas, monospace",
  },
  text: {
    xs: '0.75rem',
    sm: '0.875rem',
    base: '1rem',
    lg: '1.125rem',
    xl: '1.25rem',
    '2xl': '1.5rem',
    '3xl': '1.875rem',
  },
  weight: { regular: '400', medium: '500', semibold: '600', bold: '700' },
  // 4 px grid
  space: {
    '1': '0.25rem',
    '2': '0.5rem',
    '3': '0.75rem',
    '4': '1rem',
    '5': '1.25rem',
    '6': '1.5rem',
    '8': '2rem',
    '10': '2.5rem',
    '12': '3rem',
  },
  radius: { sm: '4px', md: '8px', lg: '12px', pill: '999px' },
  shadow: {
    sm: '0 1px 2px rgba(15, 23, 42, 0.06)',
    md: '0 1px 3px rgba(15, 23, 42, 0.08), 0 4px 12px rgba(15, 23, 42, 0.06)',
    lg: '0 12px 32px rgba(15, 23, 42, 0.16)',
  },
  layout: { maxWidth: '80rem', headerHeight: '4rem' },
} as const;

function kebab(name: string): string {
  return name.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`);
}

export function themeVariables(): Record<string, string> {
  const vars: Record<string, string> = {};
  const groups: [string, Record<string, string>][] = [
    ['color', theme.color],
    ['font', theme.font],
    ['text', theme.text],
    ['weight', theme.weight],
    ['space', theme.space],
    ['radius', theme.radius],
    ['shadow', theme.shadow],
    ['layout', theme.layout],
  ];
  for (const [prefix, group] of groups) {
    for (const [key, value] of Object.entries(group)) vars[`--${prefix}-${kebab(key)}`] = value;
  }
  return vars;
}

export function applyTheme(root: HTMLElement = document.documentElement): void {
  for (const [name, value] of Object.entries(themeVariables())) {
    root.style.setProperty(name, value);
  }
}
