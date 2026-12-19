import React from 'react';
import { useCurrentFrame, useVideoConfig } from 'remotion';
import { DESIGN_SYSTEM, TimedSegment } from '../theme/designSystem';

export const KineticSubtitles: React.FC<{ segments: TimedSegment[] }> = ({ segments }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  const active = segments.find((s) => t >= s.start_sec && t <= s.end_sec + 0.15);
  if (!active || !active.text) return null;

  const words = active.text.split(/\s+/).filter(Boolean);
  const segProgress = Math.min(
    1,
    Math.max(0, (t - active.start_sec) / Math.max(0.4, active.duration_sec))
  );
  const activeWordIdx = Math.min(words.length - 1, Math.floor(segProgress * words.length));

  // Show a rolling window of up to 7 words for clean readability
  const windowStart = Math.max(0, activeWordIdx - 3);
  const windowWords = words.slice(windowStart, windowStart + 7);

  return (
    <div
      style={{
        position: 'absolute',
        bottom: DESIGN_SYSTEM.safeZone.bottom - 90,
        left: DESIGN_SYSTEM.safeZone.left,
        right: DESIGN_SYSTEM.safeZone.right,
        display: 'flex',
        justifyContent: 'center',
        zIndex: 40,
      }}
    >
      <div
        style={{
          backgroundColor: 'rgba(8, 11, 14, 0.86)',
          border: `1px solid ${DESIGN_SYSTEM.colors.bgCardBorder}`,
          borderRadius: 18,
          padding: '16px 26px',
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'center',
          gap: '8px 12px',
          boxShadow: '0 12px 36px rgba(0,0,0,0.55)',
        }}
      >
        {windowWords.map((w, i) => {
          const globalIdx = windowStart + i;
          const isCurrent = globalIdx === activeWordIdx;
          return (
            <span
              key={`${globalIdx}-${w}`}
              style={{
                fontSize: 40,
                fontWeight: 800,
                lineHeight: 1.25,
                color: isCurrent ? DESIGN_SYSTEM.colors.accent : DESIGN_SYSTEM.colors.textPrimary,
                transform: isCurrent ? 'scale(1.06)' : 'scale(1)',
                transition: 'transform 80ms ease',
              }}
            >
              {w}
            </span>
          );
        })}
      </div>
    </div>
  );
};
