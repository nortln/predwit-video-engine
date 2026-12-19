import React from 'react';
import { AbsoluteFill, Sequence, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { DESIGN_SYSTEM, VideoCompositionProps } from '../theme/designSystem';
import { BroadcastBackdrop } from '../components/BroadcastBackdrop';
import { ProgressBar } from '../components/ProgressBar';
import { KineticSubtitles } from '../components/KineticSubtitles';
import { HookBanner } from '../components/HookBanner';
import { BrandOutro } from '../components/BrandOutro';

export const DailyBriefing: React.FC<VideoCompositionProps> = ({
  hook,
  timedSegments,
  payload,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const games: any[] = payload?.featured_games || [];
  const outroStart = Math.max(fps * 4, durationInFrames - Math.round(fps * 4.5));

  return (
    <AbsoluteFill>
      <BroadcastBackdrop sport="DAILY BRIEFING" />
      <ProgressBar />

      <div
        style={{
          position: 'absolute',
          top: DESIGN_SYSTEM.safeZone.top,
          left: DESIGN_SYSTEM.safeZone.left,
          right: DESIGN_SYSTEM.safeZone.left,
          display: 'flex',
          flexDirection: 'column',
          gap: 24,
        }}
      >
        <HookBanner hook={hook} badge="DAILY SLATE" />

        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {games.slice(0, 4).map((g, idx) => {
            const appear = spring({
              frame: Math.max(0, frame - (14 + idx * 14)),
              fps,
              config: { damping: 16, stiffness: 120 },
            });
            const pick = g?.prediction?.best_picks || g?.prediction?.winner || 'Scheduled';
            const conf = g?.prediction?.winner_confidence;
            return (
              <div
                key={idx}
                style={{
                  backgroundColor: DESIGN_SYSTEM.colors.bgCard,
                  border: `1px solid ${DESIGN_SYSTEM.colors.bgCardBorder}`,
                  borderRadius: 22,
                  padding: '20px 24px',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  opacity: appear,
                  transform: `translateY(${(1 - appear) * 24}px)`,
                }}
              >
                <div style={{ display: 'flex', flexDirection: 'column', gap: 6, maxWidth: '66%' }}>
                  <span style={{ color: DESIGN_SYSTEM.colors.accent, fontSize: 18, fontWeight: 700, textTransform: 'uppercase' }}>
                    {g.league || g.sport}
                  </span>
                  <span style={{ color: DESIGN_SYSTEM.colors.textPrimary, fontSize: 28, fontWeight: 800 }}>
                    {g.home_team} vs {g.away_team}
                  </span>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <div style={{ color: DESIGN_SYSTEM.colors.accent, fontSize: 24, fontWeight: 800 }}>
                    {pick}
                  </div>
                  {conf ? (
                    <div style={{ color: DESIGN_SYSTEM.colors.textSecondary, fontSize: 20, fontWeight: 600 }}>
                      {conf}% conf.
                    </div>
                  ) : null}
                </div>
              </div>
            );
          })}
        </div>

        <Sequence from={outroStart} layout="none">
          <BrandOutro />
        </Sequence>
      </div>

      <KineticSubtitles segments={timedSegments} />
    </AbsoluteFill>
  );
};
