const symbols = {
  video: <><rect x="2" y="5" width="14" height="14" rx="2.5"/><path d="m16 10 6-3.5v11L16 14"/></>,
  stop: <rect x="5" y="5" width="14" height="14" rx="2" fill="currentColor"/>,
  book: <><path d="M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5Q16 3 12 6v14"/></>,
  arrow: <path d="M5 19 19 5M6 5h13v13"/>,
  moon: <path d="M20.5 14A9 9 0 0 1 10 3.5 9 9 0 1 0 20.5 14Z"/>,
  sun: <><circle cx="12" cy="12" r="4"/><path d="M12 1v2m0 18v2M1 12h2m18 0h2M4 4l1.5 1.5m13 13L20 20M4 20l1.5-1.5m13-13L20 4"/></>,
  lock: <><rect x="4.5" y="10" width="15" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3m-4 5v1"/></>,
  expand: <path d="M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5"/>,
  shrink: <path d="M9 4v5H4m16 0h-5V4m0 16v-5h5M4 15h5v5"/>,
  monitor: <><rect x="2" y="4" width="20" height="13.5" rx="2"/><path d="M12 18v3m-4 0h8"/></>,
  reset: <path d="M3 4v6h6M3 10a9 9 0 1 1 1.3 7"/>,
  target: <><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1" fill="currentColor"/></>,
  close: <path d="m5 5 14 14m0-14L5 19"/>,
  check: <path d="m4 13 5 5L20 6"/>,
  right: <path d="M4 12h16m-6-6 6 6-6 6"/>,
};

export function Icon({ name, size = 20 }: { name: keyof typeof symbols; size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    {symbols[name]}
  </svg>;
}
