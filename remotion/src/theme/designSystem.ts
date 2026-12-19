export const DESIGN_SYSTEM = {
  colors: {
    bgPrimary: '#080B0E',
    bgSecondary: '#10151C',
    bgCard: 'rgba(18, 24, 32, 0.88)',
    bgCardBorder: 'rgba(255, 255, 255, 0.10)',
    accent: '#00E676',
    accentDim: 'rgba(0, 230, 118, 0.16)',
    accentGlow: 'rgba(0, 230, 118, 0.38)',
    secondaryAccent: '#38BDF8',
    warning: '#FBBF24',
    textPrimary: '#FFFFFF',
    textSecondary: '#94A3B8',
    textMuted: '#64748B',
  },
  typography: {
    fontFamily: "'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif",
    monoFamily: "'JetBrains Mono', 'Consolas', monospace",
  },
  safeZone: {
    top: 130,
    bottom: 330,
    left: 56,
    right: 120,
  },
  fps: 30,
  width: 1080,
  height: 1920,
} as const;

export interface TimedSegment {
  id: string;
  text: string;
  sfx?: string;
  visual_beat?: string;
  start_sec: number;
  end_sec: number;
  duration_sec: number;
}

export interface KeyStat {
  label: string;
  value: string;
  accent?: boolean;
}

export interface VideoCompositionProps {
  title: string;
  hook: string;
  formatType: string;
  sport: string;
  durationSec: number;
  timedSegments: TimedSegment[];
  keyStats: KeyStat[];
  payload: Record<string, any>;
  platformVariant?: 'tiktok' | 'youtube_shorts';
}
