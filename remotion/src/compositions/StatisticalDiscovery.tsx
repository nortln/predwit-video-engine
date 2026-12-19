import React from 'react';
import { AbsoluteFill, Sequence, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { DESIGN_SYSTEM, VideoCompositionProps } from '../theme/designSystem';
import { BroadcastBackdrop } from '../components/BroadcastBackdrop';
import { ProgressBar } from '../components/ProgressBar';
import { KineticSubtitles } from '../components/KineticSubtitles';
import { HookBanner } from '../components/HookBanner';
import { MatchHeader } from '../components/MatchHeader';
import { AnimatedStatBar } from '../components/AnimatedStatBar';
import { BrandOutro } from '../components/BrandOutro';

export const StatisticalDiscovery: React.FC<VideoCompositionProps> = ({
  hook,
  sport,
  timedSegments,
  keyStats,
  payload,
  platformVariant = 'youtube_shorts',
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const match = payload?.match || {};
  const delta = payload?.edge_delta_pct;
  const isTikTok = platformVariant === 'tiktok';
  const outroStart = Math.max(fps * 4, durationInFrames - Math.round(fps * 4.5));
  const cardPop = spring({ frame: Math.max(0, frame - 18), fps, config: { damping: 15, stiffness: 110 } });

  return (
    <AbsoluteFill>
      <BroadcastBackdrop sport={sport} />
      <ProgressBar />

      <div
        style={{
          position: 'absolute',
          top: DESIGN_SYSTEM.safeZone.top,
          left: DESIGN_SYSTEM.safeZone.left,
          right: DESIGN_SYSTEM.safeZone.left,
          display: 'flex',
          flexDirection: 'column',
          gap: 28,
        }}
      >
        <HookBanner hook={hook} badge="STATISTICAL ANOMALY" />

        <MatchHeader
          homeTeam={match.home_team || 'Home'}
          awayTeam={match.away_team || 'Away'}
          homeLogo={match.home_logo}
          awayLogo={match.away_logo}
          league={match.league || 'Featured League'}
        />

        <Sequence from={Math.round(fps * 1.5)} durationInFrames={outroStart - Math.round(fps * 1.5)} layout="none">
          <div
            style={{
              backgroundColor: DESIGN_SYSTEM.colors.bgCard,
              border: `1.5px solid ${DESIGN_SYSTEM.colors.accent}`,
              borderRadius: 28,
              padding: '30px',
              display: 'flex',
              flexDirection: 'column',
              gap: 22,
              opacity: cardPop,
              transform: `scale(${0.94 + 0.06 * cardPop})`,
            }}
          >
            {delta !== undefined && (
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ color: DESIGN_SYSTEM.colors.textSecondary, fontSize: 26, fontWeight: 700 }}>
                  MODEL VS MARKET GAP
                </span>
                <span style={{ color: DESIGN_SYSTEM.colors.accent, fontSize: 48, fontWeight: 900 }}>
                  {delta > 0 ? `+${delta}%` : `${delta}%`}
                </span>
              </div>
            )}
            {keyStats.slice(0, 3).map((st, idx) => (
              <AnimatedStatBar
                key={idx}
                label={st.label}
                valueText={st.value}
                percent={parseFloat(st.value) || 72}
                delayFrames={12 + idx * 12}
                accent={Boolean(st.accent)}
              />
            ))}
          </div>
        </Sequence>

        <Sequence from={outroStart} layout="none">
          <BrandOutro showDomain={!isTikTok} />
        </Sequence>
      </div>

      <KineticSubtitles segments={timedSegments} />
    </AbsoluteFill>
  );
};
