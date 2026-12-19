import React from 'react';
import { AbsoluteFill, Sequence, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { DESIGN_SYSTEM, VideoCompositionProps } from '../theme/designSystem';
import { BroadcastBackdrop } from '../components/BroadcastBackdrop';
import { ProgressBar } from '../components/ProgressBar';
import { KineticSubtitles } from '../components/KineticSubtitles';
import { HookBanner } from '../components/HookBanner';
import { BrandOutro } from '../components/BrandOutro';

export const ProductDemo: React.FC<VideoCompositionProps> = ({
  hook,
  timedSegments,
  payload,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const feature = payload?.feature || {};
  const steps: string[] = feature.steps || [];
  const outroStart = Math.max(fps * 4, durationInFrames - Math.round(fps * 4.5));

  return (
    <AbsoluteFill>
      <BroadcastBackdrop sport="PREDWIT APP" />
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
        <HookBanner hook={hook} badge="APP WORKFLOW" />

        <div
          style={{
            backgroundColor: DESIGN_SYSTEM.colors.bgCard,
            border: `1.5px solid ${DESIGN_SYSTEM.colors.accent}`,
            borderRadius: 32,
            padding: '30px',
            display: 'flex',
            flexDirection: 'column',
            gap: 20,
          }}
        >
          <div style={{ color: DESIGN_SYSTEM.colors.textSecondary, fontSize: 24, fontWeight: 600 }}>
            {feature.subtitle || 'Real-time Predwit Sports Intelligence'}
          </div>

          {steps.map((stepText, idx) => {
            const appear = spring({
              frame: Math.max(0, frame - (16 + idx * 18)),
              fps,
              config: { damping: 16, stiffness: 110 },
            });
            return (
              <div
                key={idx}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 18,
                  padding: '18px 20px',
                  borderRadius: 18,
                  backgroundColor: 'rgba(255,255,255,0.04)',
                  border: `1px solid ${DESIGN_SYSTEM.colors.bgCardBorder}`,
                  opacity: appear,
                  transform: `translateX(${(1 - appear) * 32}px)`,
                }}
              >
                <div
                  style={{
                    width: 44,
                    height: 44,
                    borderRadius: 12,
                    backgroundColor: DESIGN_SYSTEM.colors.accentDim,
                    color: DESIGN_SYSTEM.colors.accent,
                    fontSize: 24,
                    fontWeight: 900,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    flexShrink: 0,
                  }}
                >
                  {idx + 1}
                </div>
                <span style={{ color: DESIGN_SYSTEM.colors.textPrimary, fontSize: 26, fontWeight: 700, lineHeight: 1.3 }}>
                  {stepText}
                </span>
              </div>
            );
          })}
        </div>

        <Sequence from={outroStart} layout="none">
          <BrandOutro subtitle="Try Predwit AI on iOS, Android, and Web." />
        </Sequence>
      </div>

      <KineticSubtitles segments={timedSegments} />
    </AbsoluteFill>
  );
};
